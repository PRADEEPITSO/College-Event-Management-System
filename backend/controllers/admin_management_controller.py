import csv
import io
from datetime import datetime

from flask import Response, g, request

from extensions import bcrypt
from database import execute_query, fetch_all, fetch_one, paginate, transaction
from middleware.auth import require_role
from middleware.errors import APIError
from middleware.validators import (
    clean_string, json_body, parse_bool, parse_int, pagination_args,
    require_fields, search_arg, valid_email, valid_password,
)
from models.constants import REGISTRATION_SELECT


# ---------------------------------------------------------------------------
# Registrations
# ---------------------------------------------------------------------------

@require_role('admin')
def list_registrations():
    page, limit, offset = pagination_args(100)
    search = search_arg()
    status = (request.args.get('status') or '').lower()
    event_id = (request.args.get('event_id') or '').strip()
    where, params = [], []
    if search:
        where.append('(s.student_name LIKE %s OR s.email LIKE %s OR s.roll_number LIKE %s OR e.event_title LIKE %s)')
        like = f'%{search}%'
        params.extend([like, like, like, like])
    if status in ('confirmed', 'cancelled'):
        where.append('r.status = %s')
        params.append('Registered' if status == 'confirmed' else 'Cancelled')
    if event_id.isdigit():
        where.append('r.event_id = %s')
        params.append(int(event_id))
    clause = (' WHERE ' + ' AND '.join(where)) if where else ''
    total = fetch_one(
        f'SELECT COUNT(*) AS total FROM registrations r '
        f'JOIN students s ON s.student_id = r.student_id JOIN events e ON e.event_id = r.event_id{clause}',
        tuple(params),
    )['total']
    rows = fetch_all(
        f'{REGISTRATION_SELECT}{clause} ORDER BY r.registered_at DESC LIMIT %s OFFSET %s',
        tuple(params + [limit, offset]),
    )
    return paginate(rows, total, page, limit), 200


@require_role('admin')
def update_registration(registration_id: int):
    data = json_body()
    require_fields(data, 'status')
    status = clean_string(data['status'], 'status', 1, 20).lower()
    if status not in ('confirmed', 'cancelled'):
        raise APIError('Status must be confirmed or cancelled.', 400)

    with transaction() as cur:
        cur.execute('SELECT * FROM registrations WHERE registration_id = %s FOR UPDATE', (registration_id,))
        reg = cur.fetchone()
        if not reg:
            raise APIError('Registration not found.', 404)
        if status == 'confirmed' and reg['status'] != 'Registered':
            cur.execute('SELECT * FROM events WHERE event_id = %s FOR UPDATE', (reg['event_id'],))
            event = cur.fetchone()
            cur.execute("SELECT COUNT(*) AS total FROM registrations WHERE event_id = %s AND status = 'Registered'", (reg['event_id'],))
            if cur.fetchone()['total'] >= event['capacity']:
                raise APIError('Event capacity is full; cancel another registration first.', 400)
        cur.execute(
            'UPDATE registrations SET status = %s WHERE registration_id = %s',
            ('Registered' if status == 'confirmed' else 'Cancelled', registration_id),
        )
    return {
        'message': 'Registration updated successfully.',
        'registration': fetch_one(f'{REGISTRATION_SELECT} WHERE r.registration_id = %s', (registration_id,)),
    }, 200


@require_role('admin')
def delete_registration(registration_id: int):
    reg = fetch_one(
        'SELECT student_id, event_id FROM registrations WHERE registration_id = %s',
        (registration_id,),
    )
    if not reg:
        raise APIError('Registration not found.', 404)
    execute_query('DELETE FROM attendance WHERE registration_id = %s', (registration_id,))
    execute_query(
        'DELETE FROM event_feedback WHERE student_id = %s AND event_id = %s',
        (reg['student_id'], reg['event_id']),
    )
    execute_query('DELETE FROM registrations WHERE registration_id = %s', (registration_id,))
    return {'message': 'Registration deleted successfully.'}, 200


# ---------------------------------------------------------------------------
# Attendance
# ---------------------------------------------------------------------------

@require_role('admin')
def list_attendance():
    page, limit, offset = pagination_args(100)
    search = search_arg()
    event_id = (request.args.get('event_id') or '').strip()
    status = (request.args.get('status') or '').lower()
    where = ["r.status = 'Registered'"]
    params = []
    if search:
        where.append('(s.student_name LIKE %s OR s.roll_number LIKE %s OR e.event_title LIKE %s)')
        like = f'%{search}%'
        params.extend([like, like, like])
    if event_id.isdigit():
        where.append('r.event_id = %s')
        params.append(int(event_id))
    if status in ('present', 'absent'):
        where.append('COALESCE(att.attendance_status, \'Absent\') = %s')
        params.append('Present' if status == 'present' else 'Absent')
    clause = ' AND '.join(where)
    total = fetch_one(
        f'SELECT COUNT(*) AS total FROM registrations r '
        f'JOIN students s ON s.student_id = r.student_id JOIN events e ON e.event_id = r.event_id '
        f'LEFT JOIN attendance att ON att.registration_id = r.registration_id WHERE {clause}',
        tuple(params),
    )['total']
    rows = fetch_all(
        f'{REGISTRATION_SELECT} WHERE {clause} ORDER BY e.event_date DESC, s.student_name ASC LIMIT %s OFFSET %s',
        tuple(params + [limit, offset]),
    )
    return paginate(rows, total, page, limit), 200


@require_role('admin')
def mark_attendance():
    """Mark one student's attendance (upsert). Only confirmed registrations allowed."""
    data = json_body()
    require_fields(data, 'registration_id', 'status')
    registration_id = parse_int(data['registration_id'], 'registration_id', 1)
    status = clean_string(data['status'], 'status', 1, 10).lower()
    if status not in ('present', 'absent'):
        raise APIError('Attendance status must be present or absent.', 400)

    reg = fetch_one("SELECT * FROM registrations WHERE registration_id = %s AND status = 'Registered'", (registration_id,))
    if not reg:
        raise APIError('Confirmed registration not found.', 404)
    existing = fetch_one('SELECT attendance_id FROM attendance WHERE registration_id = %s', (registration_id,))
    if existing:
        execute_query(
            'UPDATE attendance SET attendance_status = %s, marked_at = NOW() WHERE attendance_id = %s',
            ('Present' if status == 'present' else 'Absent', existing['attendance_id']),
        )
        message = 'Attendance updated successfully.'
    else:
        execute_query(
            'INSERT INTO attendance (registration_id, attendance_status, marked_at) '
            'VALUES (%s, %s, NOW())',
            (registration_id, 'Present' if status == 'present' else 'Absent'),
        )
        message = 'Attendance marked successfully.'
    return {'message': message}, 200


@require_role('admin')
def bulk_mark_attendance():
    """Mark attendance for multiple registrations of the same event in one transaction."""
    data = json_body()
    require_fields(data, 'event_id', 'records')
    event_id = parse_int(data['event_id'], 'event_id', 1)
    records = data['records']
    if not isinstance(records, list) or not records:
        raise APIError('records must be a non-empty list.', 400)
    if not fetch_one('SELECT 1 FROM events WHERE event_id = %s', (event_id,)):
        raise APIError('Event not found.', 404)

    admin_id = g.current_user['id']
    updated = 0
    with transaction() as cur:
        for rec in records:
            if not isinstance(rec, dict) or 'registration_id' not in rec or 'status' not in rec:
                raise APIError('Each record requires registration_id and status.', 400)
            reg_id = parse_int(rec['registration_id'], 'registration_id', 1)
            status = clean_string(rec['status'], 'status', 1, 10).lower()
            if status not in ('present', 'absent'):
                raise APIError('Attendance status must be present or absent.', 400)
            cur.execute(
                "SELECT * FROM registrations WHERE registration_id = %s AND event_id = %s AND status = 'Registered'",
                (reg_id, event_id),
            )
            reg = cur.fetchone()
            if not reg:
                raise APIError(f'Confirmed registration {reg_id} not found for this event.', 404)
            cur.execute('SELECT attendance_id FROM attendance WHERE registration_id = %s', (reg_id,))
            existing = cur.fetchone()
            if existing:
                cur.execute(
                    'UPDATE attendance SET attendance_status = %s, marked_at = NOW() WHERE attendance_id = %s',
                    ('Present' if status == 'present' else 'Absent', existing['attendance_id']),
                )
            else:
                cur.execute(
                    'INSERT INTO attendance (registration_id, attendance_status, marked_at) '
                    'VALUES (%s, %s, NOW())',
                    (reg_id, 'Present' if status == 'present' else 'Absent'),
                )
            updated += 1
    return {'message': f'Attendance saved for {updated} student(s).', 'updated': updated}, 200


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------

def _csv_response(headers, rows, filename):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(['' if v is None else v for v in row])
    return Response(
        buf.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment; filename="{filename}"'},
    )


@require_role('admin')
def report_summary():
    by_category = fetch_all(
        'SELECT c.category_name AS name, COUNT(DISTINCT e.event_id) AS events, '
        'COUNT(r.registration_id) AS registrations '
        'FROM categories c LEFT JOIN events e ON e.category_id = c.category_id '
        'LEFT JOIN registrations r ON r.event_id = e.event_id AND r.status = \'Registered\' '
        'GROUP BY c.category_id, c.category_name ORDER BY registrations DESC'
    )
    by_department = fetch_all(
        'SELECT d.department_name AS name, COUNT(DISTINCT s.student_id) AS students, '
        'COUNT(r.registration_id) AS registrations '
        'FROM departments d LEFT JOIN students s ON s.department_id = d.department_id '
        'LEFT JOIN registrations r ON r.student_id = s.student_id AND r.status = \'Registered\' '
        'GROUP BY d.department_id, d.department_name ORDER BY registrations DESC'
    )
    by_event = fetch_all(
        'SELECT e.event_id, e.event_title AS title, e.event_date, e.capacity, '
        "CASE WHEN e.status = 'Published' THEN 1 ELSE 0 END AS is_published, c.category_name AS category, "
        "(SELECT COUNT(*) FROM registrations r WHERE r.event_id = e.event_id AND r.status = 'Registered') AS registrations, "
        "(SELECT COUNT(*) FROM attendance a JOIN registrations rr ON rr.registration_id = a.registration_id "
        "WHERE rr.event_id = e.event_id AND a.attendance_status = 'Present') AS present "
        'FROM events e JOIN categories c ON c.category_id = e.category_id ORDER BY e.event_date DESC'
    )
    feedback = fetch_one(
        'SELECT COUNT(*) AS total_responses, ROUND(AVG(rating), 2) AS average_rating FROM event_feedback'
    )
    monthly = fetch_all(
        "SELECT DATE_FORMAT(registered_at, '%Y-%m') AS month, COUNT(*) AS total "
        "FROM registrations WHERE status = 'Registered' GROUP BY month ORDER BY month DESC LIMIT 12"
    )
    return {
        'by_category': by_category,
        'by_department': by_department,
        'by_event': by_event,
        'feedback': feedback,
        'monthly_registrations': monthly,
        'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    }, 200


@require_role('admin')
def report_registrations_csv():
    event_id = (request.args.get('event_id') or '').strip()
    status = (request.args.get('status') or '').lower()
    where, params = [], []
    if event_id.isdigit():
        where.append('r.event_id = %s')
        params.append(int(event_id))
    if status in ('confirmed', 'cancelled'):
        where.append('r.status = %s')
        params.append('Registered' if status == 'confirmed' else 'Cancelled')
    clause = (' WHERE ' + ' AND '.join(where)) if where else ''
    rows = fetch_all(f'{REGISTRATION_SELECT}{clause} ORDER BY r.registered_at DESC', tuple(params))
    return _csv_response(
        ['Registration ID', 'Student Name', 'Roll Number', 'Email', 'Department', 'Event', 'Category',
         'Event Date', 'Status', 'Registered At', 'Attendance'],
        [[r['registration_id'], r['student_name'], r['roll_number'], r['student_email'], r['department_name'],
          r['event_title'], r['category_name'], r['event_date'], r['status'], r['registered_at'],
          r['attendance_status'] or 'not marked'] for r in rows],
        'registrations_report.csv',
    )


@require_role('admin')
def report_attendance_csv():
    event_id = (request.args.get('event_id') or '').strip()
    where = ["r.status = 'Registered'"]
    params = []
    if event_id.isdigit():
        where.append('r.event_id = %s')
        params.append(int(event_id))
    rows = fetch_all(
        f'{REGISTRATION_SELECT} WHERE {" AND ".join(where)} ORDER BY e.event_date DESC, s.student_name',
        tuple(params),
    )
    return _csv_response(
        ['Event', 'Event Date', 'Student Name', 'Roll Number', 'Department', 'Attendance', 'Marked At'],
        [[r['event_title'], r['event_date'], r['student_name'], r['roll_number'], r['department_name'],
          r['attendance_status'] or 'not marked', r['marked_at']] for r in rows],
        'attendance_report.csv',
    )


@require_role('admin')
def report_events_csv():
    rows = fetch_all(
        'SELECT e.event_id, e.event_title AS title, c.category_name AS category, e.venue, e.event_date, e.registration_deadline, '
        'e.capacity, CASE WHEN e.status = \'Published\' THEN 1 ELSE 0 END AS is_published, '
        "(SELECT COUNT(*) FROM registrations r WHERE r.event_id = e.event_id AND r.status = 'Registered') AS registrations, "
        "(SELECT COUNT(*) FROM attendance a JOIN registrations rr ON rr.registration_id = a.registration_id "
        "WHERE rr.event_id = e.event_id AND a.attendance_status = 'Present') AS present "
        'FROM events e JOIN categories c ON c.category_id = e.category_id ORDER BY e.event_date DESC'
    )
    return _csv_response(
        ['Event ID', 'Title', 'Category', 'Venue', 'Event Date', 'Deadline', 'Capacity',
         'Published', 'Registrations', 'Present'],
        [[r['event_id'], r['title'], r['category'], r['venue'], r['event_date'], r['registration_deadline'],
          r['capacity'], 'Yes' if r['is_published'] else 'No', r['registrations'], r['present']] for r in rows],
        'events_report.csv',
    )


# ---------------------------------------------------------------------------
# Admin Profile
# ---------------------------------------------------------------------------

@require_role('admin')
def get_profile():
    row = fetch_one('SELECT admin_id, full_name, email, created_at FROM admins WHERE admin_id = %s', (g.current_user['id'],))
    return {'profile': row}, 200


@require_role('admin')
def update_profile():
    data = json_body()
    admin_id = g.current_user['id']
    existing = fetch_one('SELECT * FROM admins WHERE admin_id = %s', (admin_id,))
    full_name = clean_string(data.get('full_name', existing['full_name']), 'full_name', 2, 100)
    email = valid_email(data.get('email', existing['email']))
    dup = fetch_one('SELECT admin_id FROM admins WHERE email = %s', (email,))
    if dup and dup['admin_id'] != admin_id:
        raise APIError('Email is already in use by another administrator.', 409)

    password_hash = existing['password_hash']
    if data.get('new_password') or data.get('password'):
        if not bcrypt.check_password_hash(existing['password_hash'], data.get('current_password', '')):
            raise APIError('Current password is incorrect.', 400)
        password_hash = bcrypt.generate_password_hash(valid_password(data.get('new_password') or data['password'])).decode('utf-8')

    execute_query('UPDATE admins SET full_name = %s, email = %s, password_hash = %s WHERE admin_id = %s',
                  (full_name, email, password_hash, admin_id))
    return {
        'message': 'Profile updated successfully',
        'profile': fetch_one('SELECT admin_id, full_name, email, created_at FROM admins WHERE admin_id = %s', (admin_id,)),
    }, 200
