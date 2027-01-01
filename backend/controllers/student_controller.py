from datetime import datetime

from flask import g, request

from extensions import bcrypt
from database import execute_query, fetch_all, fetch_one, paginate, transaction
from middleware.auth import require_role
from middleware.errors import APIError
from middleware.validators import (
    clean_string, json_body, parse_int, pagination_args, require_fields, valid_phone,
)
from models.constants import REGISTRATION_SELECT, STUDENT_SELECT


@require_role('student')
def get_profile():
    row = fetch_one(f'{STUDENT_SELECT} WHERE s.student_id = %s', (g.current_user['id'],))
    return {'profile': row}, 200


@require_role('student')
def update_profile():
    data = json_body()
    student_id = g.current_user['id']
    existing = fetch_one('SELECT * FROM students WHERE student_id = %s', (student_id,))
    if not existing:
        raise APIError('Student not found.', 404)

    full_name = clean_string(data.get('full_name', existing['student_name']), 'full_name', 2, 120)
    phone = valid_phone(data['phone']) if 'phone' in data else existing['phone']
    department_id = parse_int(data.get('department_id', existing['department_id']), 'department_id', 1)
    year_value = data.get('year_of_study', existing['year_of_study'])
    year_of_study = None if year_value in (None, '') else parse_int(year_value, 'year_of_study', 1, 5)

    if not fetch_one('SELECT 1 FROM departments WHERE department_id = %s', (department_id,)):
        raise APIError('Selected department does not exist.', 400)

    password_hash = existing['password_hash']
    if data.get('new_password') or data.get('password'):
        if not bcrypt.check_password_hash(existing['password_hash'], data.get('current_password', '')):
            raise APIError('Current password is incorrect.', 400)
        from middleware.validators import valid_password
        password_hash = bcrypt.generate_password_hash(valid_password(data.get('new_password') or data['password'])).decode('utf-8')

    execute_query(
        'UPDATE students SET student_name = %s, phone = %s, department_id = %s, year_of_study = %s, password_hash = %s '
        'WHERE student_id = %s',
        (full_name, phone, department_id, year_of_study, password_hash, student_id),
    )
    return {'message': 'Profile updated successfully', 'profile': fetch_one(f'{STUDENT_SELECT} WHERE s.student_id = %s', (student_id,))}, 200


@require_role('student')
def my_registrations():
    page, limit, offset = pagination_args(50)
    student_id = g.current_user['id']
    status = (request.args.get('status') or '').lower()
    where = ['r.student_id = %s']
    params = [student_id]
    if status in ('confirmed', 'cancelled'):
        where.append('r.status = %s')
        params.append('Registered' if status == 'confirmed' else 'Cancelled')
    clause = ' AND '.join(where)
    total = fetch_one(f'SELECT COUNT(*) AS total FROM registrations r WHERE {clause}', tuple(params))['total']
    rows = fetch_all(
        f'{REGISTRATION_SELECT} WHERE {clause} ORDER BY r.registered_at DESC LIMIT %s OFFSET %s',
        tuple(params + [limit, offset]),
    )
    return paginate(rows, total, page, limit), 200


@require_role('student')
def register_for_event(event_id: int):
    """Register only for published events before deadline and within capacity; no duplicates."""
    student_id = g.current_user['id']
    now = datetime.now()

    with transaction() as cur:
        cur.execute('SELECT * FROM events WHERE event_id = %s FOR UPDATE', (event_id,))
        event = cur.fetchone()
        if not event:
            raise APIError('Event not found.', 404)
        if event['status'] != 'Published':
            raise APIError('This event is not published and cannot be registered for.', 403)
        if now > event['registration_deadline']:
            raise APIError('Registration deadline has passed for this event.', 400)

        cur.execute(
            'SELECT * FROM registrations WHERE student_id = %s AND event_id = %s',
            (student_id, event_id),
        )
        existing = cur.fetchone()
        if existing and existing['status'] == 'Registered':
            raise APIError('You are already registered for this event.', 409)

        cur.execute(
            "SELECT COUNT(*) AS total FROM registrations WHERE event_id = %s AND status = 'Registered'",
            (event_id,),
        )
        confirmed = cur.fetchone()['total']
        if confirmed >= event['capacity']:
            raise APIError('Event capacity has been reached.', 400)

        if existing:
            cur.execute(
                "UPDATE registrations SET status = 'Registered', registered_at = NOW() WHERE registration_id = %s",
                (existing['registration_id'],),
            )
            registration_id = existing['registration_id']
            message = 'Registration confirmed successfully.'
        else:
            cur.execute(
                "INSERT INTO registrations (student_id, event_id, status) VALUES (%s, %s, 'Registered')",
                (student_id, event_id),
            )
            registration_id = cur.lastrowid
            message = 'Registered for event successfully.'

    return {
        'message': message,
        'registration': fetch_one(f'{REGISTRATION_SELECT} WHERE r.registration_id = %s', (registration_id,)),
    }, 201


@require_role('student')
def cancel_registration(registration_id: int):
    student_id = g.current_user['id']
    with transaction() as cur:
        cur.execute(
            'SELECT r.*, e.event_date FROM registrations r JOIN events e ON e.event_id = r.event_id '
            'WHERE r.registration_id = %s AND r.student_id = %s FOR UPDATE',
            (registration_id, student_id),
        )
        row = cur.fetchone()
        if not row:
            raise APIError('Registration not found.', 404)
        if row['status'] == 'Cancelled':
            raise APIError('This registration is already cancelled.', 400)
        event_date = row['event_date']
        if hasattr(event_date, 'date'):
            event_date = event_date.date()
        if datetime.now().date() > event_date:
            raise APIError('Cannot cancel registration after the event has started.', 400)
        cur.execute("UPDATE registrations SET status = 'Cancelled' WHERE registration_id = %s", (registration_id,))
    return {'message': 'Registration cancelled successfully.'}, 200


@require_role('student')
def submit_feedback(event_id: int):
    data = json_body()
    require_fields(data, 'rating')
    rating = parse_int(data['rating'], 'rating', 1, 5)
    comment = clean_string(data['comment'], 'comment', 0, 1000) if data.get('comment') else None
    student_id = g.current_user['id']

    reg = fetch_one(
        "SELECT * FROM registrations WHERE student_id = %s AND event_id = %s AND status = 'Registered'",
        (student_id, event_id),
    )
    if not reg:
        raise APIError('Only confirmed registrants can submit feedback.', 403)

    existing = fetch_one(
        'SELECT feedback_id FROM event_feedback WHERE student_id = %s AND event_id = %s',
        (student_id, event_id),
    )
    if existing:
        execute_query(
            'UPDATE event_feedback SET rating = %s, comments = %s WHERE feedback_id = %s',
            (rating, comment, existing['feedback_id']),
        )
        return {'message': 'Feedback updated successfully.'}, 200
    execute_query(
        'INSERT INTO event_feedback (student_id, event_id, rating, comments) VALUES (%s, %s, %s, %s)',
        (student_id, event_id, rating, comment),
    )
    return {'message': 'Feedback submitted successfully.'}, 201
