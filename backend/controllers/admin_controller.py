from datetime import datetime

from flask import g, request

from extensions import bcrypt
from database import execute_query, fetch_all, fetch_one, paginate
from middleware.auth import require_role
from middleware.errors import APIError
from middleware.validators import (
    clean_string, json_body, parse_bool, parse_datetime, parse_int,
    pagination_args, require_fields, search_arg, valid_email, valid_password,
    valid_phone, valid_roll_number,
)
from models.constants import EVENT_SELECT, REGISTRATION_SELECT, STUDENT_SELECT


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

@require_role('admin')
def dashboard_stats():
    def count(query, params=()):
        return fetch_one(query, params)['total']

    total_students = count('SELECT COUNT(*) AS total FROM students')
    total_events = count('SELECT COUNT(*) AS total FROM events')
    published_events = count("SELECT COUNT(*) AS total FROM events WHERE status = 'Published'")
    total_categories = count('SELECT COUNT(*) AS total FROM categories')
    total_registrations = count("SELECT COUNT(*) AS total FROM registrations WHERE status = 'Registered'")
    total_attendance = count("SELECT COUNT(*) AS total FROM attendance WHERE attendance_status = 'Present'")
    present_marked = count("SELECT COUNT(*) AS total FROM attendance")
    attendance_rate = round((total_attendance / present_marked * 100), 1) if present_marked else 0.0

    upcoming_events = fetch_all(
        f"{EVENT_SELECT} WHERE e.status = 'Published' AND e.event_date >= NOW() ORDER BY e.event_date ASC LIMIT 5"
    )
    for ev in upcoming_events:
        ev['is_published'] = bool(ev['is_published'])
        ev['available_seats'] = max(0, ev['capacity'] - ev['registered_count'])

    recent_registrations = fetch_all(
        f'{REGISTRATION_SELECT} ORDER BY r.registered_at DESC LIMIT 5'
    )
    registrations_by_category = fetch_all(
        "SELECT c.category_name AS category, COUNT(r.registration_id) AS total "
        "FROM registrations r JOIN events e ON e.event_id = r.event_id "
        "JOIN categories c ON c.category_id = e.category_id "
        "WHERE r.status = 'Registered' GROUP BY c.category_id, c.category_name ORDER BY total DESC"
    )
    return {
        'stats': {
            'total_students': total_students,
            'total_events': total_events,
            'published_events': published_events,
            'draft_events': total_events - published_events,
            'total_categories': total_categories,
            'total_registrations': total_registrations,
            'attendance_marked': present_marked,
            'attendance_present': total_attendance,
            'attendance_rate': attendance_rate,
        },
        'upcoming_events': upcoming_events,
        'recent_registrations': recent_registrations,
        'registrations_by_category': registrations_by_category,
    }, 200


# ---------------------------------------------------------------------------
# Students
# ---------------------------------------------------------------------------

@require_role('admin')
def list_students():
    page, limit, offset = pagination_args(100)
    search = search_arg()
    department_id = _optional_arg('department_id')
    where, params = [], []
    if search:
        where.append('(s.student_name LIKE %s OR s.email LIKE %s OR s.roll_number LIKE %s)')
        like = f'%{search}%'
        params.extend([like, like, like])
    if department_id:
        where.append('s.department_id = %s')
        params.append(department_id)
    clause = (' WHERE ' + ' AND '.join(where)) if where else ''
    total = fetch_one(f'SELECT COUNT(*) AS total FROM students s{clause}', tuple(params))['total']
    rows = fetch_all(f'{STUDENT_SELECT}{clause} ORDER BY s.created_at DESC LIMIT %s OFFSET %s', tuple(params + [limit, offset]))
    return paginate(rows, total, page, limit), 200


@require_role('admin')
def get_student(student_id: int):
    student = fetch_one(f'{STUDENT_SELECT} WHERE s.student_id = %s', (student_id,))
    if not student:
        raise APIError('Student not found.', 404)
    registrations = fetch_all(
        f'{REGISTRATION_SELECT} WHERE r.student_id = %s ORDER BY r.registered_at DESC', (student_id,)
    )
    return {'student': student, 'registrations': registrations}, 200


def _validate_student_fields(data: dict, existing: dict | None = None) -> dict:
    full_name = clean_string(data.get('full_name', existing['student_name'] if existing else None), 'full_name', 2, 120)
    email = valid_email(data.get('email', existing['email'] if existing else None))
    roll_number = valid_roll_number(data.get('roll_number', existing['roll_number'] if existing else None))
    phone = valid_phone(data['phone']) if 'phone' in data else (existing['phone'] if existing else None)
    department_id = parse_int(data.get('department_id', existing['department_id'] if existing else None), 'department_id', 1)
    year_value = data.get('year_of_study', existing['year_of_study'] if existing else None)
    year_of_study = None if year_value in (None, '') else parse_int(year_value, 'year_of_study', 1, 5)

    if not fetch_one('SELECT 1 FROM departments WHERE department_id = %s', (department_id,)):
        raise APIError('Selected department does not exist.', 400)
    dup_email = fetch_one('SELECT student_id FROM students WHERE email = %s', (email,))
    if dup_email and (not existing or dup_email['student_id'] != existing['student_id']):
        raise APIError('Email is already in use by another student.', 409)
    dup_roll = fetch_one('SELECT student_id FROM students WHERE roll_number = %s', (roll_number,))
    if dup_roll and (not existing or dup_roll['student_id'] != existing['student_id']):
        raise APIError('Roll number is already in use by another student.', 409)

    result = {
        'full_name': full_name, 'email': email, 'roll_number': roll_number,
        'phone': phone, 'department_id': department_id, 'year_of_study': year_of_study,
    }
    if data.get('password'):
        result['password_hash'] = bcrypt.generate_password_hash(valid_password(data['password'])).decode('utf-8')
    elif not existing:
        require_fields(data, 'password')
        result['password_hash'] = bcrypt.generate_password_hash(valid_password(data['password'])).decode('utf-8')
    return result


@require_role('admin')
def create_student():
    fields = _validate_student_fields(json_body())
    student_id = execute_query(
        'INSERT INTO students (student_name, email, roll_number, password_hash, phone, department_id, year_of_study) '
        'VALUES (%s, %s, %s, %s, %s, %s, %s)',
        (fields['full_name'], fields['email'], fields['roll_number'], fields['password_hash'],
         fields['phone'], fields['department_id'], fields['year_of_study']),
    )
    return {'message': 'Student created successfully', 'student': fetch_one(f'{STUDENT_SELECT} WHERE s.student_id = %s', (student_id,))}, 201


@require_role('admin')
def update_student(student_id: int):
    existing = fetch_one('SELECT * FROM students WHERE student_id = %s', (student_id,))
    if not existing:
        raise APIError('Student not found.', 404)
    fields = _validate_student_fields(json_body(), existing)
    if 'password_hash' in fields:
        execute_query(
            'UPDATE students SET student_name=%s, email=%s, roll_number=%s, phone=%s, department_id=%s, '
            'year_of_study=%s, password_hash=%s WHERE student_id=%s',
            (fields['full_name'], fields['email'], fields['roll_number'], fields['phone'],
             fields['department_id'], fields['year_of_study'], fields['password_hash'], student_id),
        )
    else:
        execute_query(
            'UPDATE students SET student_name=%s, email=%s, roll_number=%s, phone=%s, department_id=%s, '
            'year_of_study=%s WHERE student_id=%s',
            (fields['full_name'], fields['email'], fields['roll_number'], fields['phone'],
             fields['department_id'], fields['year_of_study'], student_id),
        )
    return {'message': 'Student updated successfully', 'student': fetch_one(f'{STUDENT_SELECT} WHERE s.student_id = %s', (student_id,))}, 200


@require_role('admin')
def delete_student(student_id: int):
    if not fetch_one('SELECT 1 FROM students WHERE student_id = %s', (student_id,)):
        raise APIError('Student not found.', 404)
    execute_query(
        'DELETE att FROM attendance att '
        'JOIN registrations r ON r.registration_id = att.registration_id '
        'WHERE r.student_id = %s',
        (student_id,),
    )
    execute_query('DELETE FROM event_feedback WHERE student_id = %s', (student_id,))
    execute_query('DELETE FROM registrations WHERE student_id = %s', (student_id,))
    execute_query('DELETE FROM students WHERE student_id = %s', (student_id,))
    return {'message': 'Student deleted successfully.'}, 200


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------

def _validate_event_fields(data: dict, existing: dict | None = None) -> dict:
    existing_title = existing['event_title'] if existing else None
    title = clean_string(data.get('title', existing_title), 'title', 3, 200)
    description = clean_string(data.get('description', existing['description'] if existing else None), 'description', 10, 5000)
    venue = clean_string(data.get('venue', existing['venue'] if existing else None), 'venue', 2, 200)
    category_id = parse_int(data.get('category_id', existing['category_id'] if existing else None), 'category_id', 1)
    capacity = parse_int(data.get('capacity', existing['capacity'] if existing else None), 'capacity', 1, 100000)
    existing_published = existing['status'] == 'Published' if existing else False
    is_published = parse_bool(data.get('is_published', existing_published), 'is_published')

    event_date = parse_datetime(data['event_date'], 'event_date') if 'event_date' in data else existing['event_date']
    deadline = parse_datetime(data['registration_deadline'], 'registration_deadline') if 'registration_deadline' in data else existing['registration_deadline']
    if not isinstance(event_date, datetime):
        event_date = parse_datetime(str(event_date), 'event_date')
    if not isinstance(deadline, datetime):
        deadline = parse_datetime(str(deadline), 'registration_deadline')
    if deadline > event_date:
        raise APIError('Registration deadline cannot be after the event date.', 400)
    if not fetch_one('SELECT 1 FROM categories WHERE category_id = %s', (category_id,)):
        raise APIError('Selected category does not exist.', 400)

    if existing:
        confirmed = fetch_one("SELECT COUNT(*) AS total FROM registrations WHERE event_id = %s AND status = 'Registered'", (existing['event_id'],))['total']
        if capacity < confirmed:
            raise APIError(f'Capacity cannot be lower than {confirmed} confirmed registrations.', 400)

    image_url = data.get('image_url', None)
    if image_url is not None and image_url != '':
        image_url = clean_string(image_url, 'image_url', 3, 500)

    return {
        'title': title, 'description': description, 'venue': venue,
        'category_id': category_id, 'capacity': capacity,
        'event_date': event_date.strftime('%Y-%m-%d %H:%M:%S'),
        'registration_deadline': deadline.strftime('%Y-%m-%d %H:%M:%S'),
        'is_published': int(is_published), 'image_url': image_url or None,
    }


@require_role('admin')
def list_events():
    page, limit, offset = pagination_args(100)
    search = search_arg()
    category_id = _optional_arg('category_id')
    published_raw = (request.args.get('published') or '').lower()
    where, params = [], []
    if search:
        where.append('(e.event_title LIKE %s OR e.description LIKE %s OR e.venue LIKE %s)')
        like = f'%{search}%'
        params.extend([like, like, like])
    if category_id:
        where.append('e.category_id = %s')
        params.append(category_id)
    if published_raw in ('true', '1'):
        where.append("e.status = 'Published'")
    elif published_raw in ('false', '0'):
        where.append("e.status != 'Published'")
    clause = (' WHERE ' + ' AND '.join(where)) if where else ''
    total = fetch_one(f'SELECT COUNT(*) AS total FROM events e{clause}', tuple(params))['total']
    rows = fetch_all(f'{EVENT_SELECT}{clause} ORDER BY e.event_date DESC LIMIT %s OFFSET %s', tuple(params + [limit, offset]))
    for ev in rows:
        ev['is_published'] = bool(ev['is_published'])
        ev['available_seats'] = max(0, ev['capacity'] - ev['registered_count'])
    return paginate(rows, total, page, limit), 200


@require_role('admin')
def get_event(event_id: int):
    row = fetch_one(f'{EVENT_SELECT} WHERE e.event_id = %s', (event_id,))
    if not row:
        raise APIError('Event not found.', 404)
    row['is_published'] = bool(row['is_published'])
    row['available_seats'] = max(0, row['capacity'] - row['registered_count'])
    return {'event': row}, 200


@require_role('admin')
def create_event():
    fields = _validate_event_fields(json_body())
    event_id = execute_query(
        'INSERT INTO events (event_title, description, category_id, venue, event_date, registration_deadline, '
        'capacity, status, admin_id) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)',
        (fields['title'], fields['description'], fields['category_id'], fields['venue'],
         fields['event_date'], fields['registration_deadline'], fields['capacity'],
         'Published' if fields['is_published'] else 'Draft', g.current_user['id']),
    )
    return {'message': 'Event created successfully', 'event': fetch_one(f'{EVENT_SELECT} WHERE e.event_id = %s', (event_id,))}, 201


@require_role('admin')
def update_event(event_id: int):
    existing = fetch_one('SELECT * FROM events WHERE event_id = %s', (event_id,))
    if not existing:
        raise APIError('Event not found.', 404)
    fields = _validate_event_fields(json_body(), existing)
    execute_query(
        'UPDATE events SET event_title=%s, description=%s, category_id=%s, venue=%s, event_date=%s, '
        'registration_deadline=%s, capacity=%s, status=%s WHERE event_id=%s',
        (fields['title'], fields['description'], fields['category_id'], fields['venue'],
         fields['event_date'], fields['registration_deadline'], fields['capacity'],
         'Published' if fields['is_published'] else 'Draft', event_id),
    )
    return {'message': 'Event updated successfully', 'event': fetch_one(f'{EVENT_SELECT} WHERE e.event_id = %s', (event_id,))}, 200


@require_role('admin')
def delete_event(event_id: int):
    if not fetch_one('SELECT 1 FROM events WHERE event_id = %s', (event_id,)):
        raise APIError('Event not found.', 404)
    execute_query(
        'DELETE att FROM attendance att '
        'JOIN registrations r ON r.registration_id = att.registration_id '
        'WHERE r.event_id = %s',
        (event_id,),
    )
    execute_query('DELETE FROM event_feedback WHERE event_id = %s', (event_id,))
    execute_query('DELETE FROM registrations WHERE event_id = %s', (event_id,))
    execute_query('DELETE FROM events WHERE event_id = %s', (event_id,))
    return {'message': 'Event deleted successfully.'}, 200


@require_role('admin')
def toggle_publish(event_id: int):
    existing = fetch_one('SELECT event_id FROM events WHERE event_id = %s', (event_id,))
    if not existing:
        raise APIError('Event not found.', 404)
    data = json_body()
    require_fields(data, 'is_published')
    is_published = int(parse_bool(data['is_published'], 'is_published'))
    execute_query(
        'UPDATE events SET status = %s WHERE event_id = %s',
        ('Published' if is_published else 'Draft', event_id),
    )
    return {'message': 'Event published successfully.' if is_published else 'Event unpublished successfully.'}, 200


# ---------------------------------------------------------------------------
# Categories
# ---------------------------------------------------------------------------

@require_role('admin')
def list_categories():
    rows = fetch_all(
        'SELECT c.category_id, c.category_name AS name, c.description, c.created_at, '
        '(SELECT COUNT(*) FROM events e WHERE e.category_id = c.category_id) AS event_count '
        'FROM categories c ORDER BY c.category_name'
    )
    return {'categories': rows}, 200


@require_role('admin')
def create_category():
    data = json_body()
    require_fields(data, 'name')
    name = clean_string(data['name'], 'name', 2, 80)
    description = clean_string(data['description'], 'description', 0, 500) if data.get('description') else None
    if fetch_one('SELECT 1 FROM categories WHERE category_name = %s', (name,)):
        raise APIError('Category with this name already exists.', 409)
    category_id = execute_query('INSERT INTO categories (category_name, description) VALUES (%s, %s)', (name, description))
    row = fetch_one('SELECT category_id, category_name AS name, description, created_at FROM categories WHERE category_id = %s', (category_id,))
    return {'message': 'Category created successfully', 'category': row}, 201


@require_role('admin')
def update_category(category_id: int):
    existing = fetch_one('SELECT * FROM categories WHERE category_id = %s', (category_id,))
    if not existing:
        raise APIError('Category not found.', 404)
    data = json_body()
    name = clean_string(data.get('name', existing['category_name']), 'name', 2, 80)
    description = clean_string(data['description'], 'description', 0, 500) if 'description' in data else existing['description']
    dup = fetch_one('SELECT category_id FROM categories WHERE category_name = %s', (name,))
    if dup and dup['category_id'] != category_id:
        raise APIError('Category with this name already exists.', 409)
    execute_query('UPDATE categories SET category_name = %s, description = %s WHERE category_id = %s', (name, description or None, category_id))
    row = fetch_one('SELECT category_id, category_name AS name, description, created_at FROM categories WHERE category_id = %s', (category_id,))
    return {'message': 'Category updated successfully', 'category': row}, 200


@require_role('admin')
def delete_category(category_id: int):
    if not fetch_one('SELECT 1 FROM categories WHERE category_id = %s', (category_id,)):
        raise APIError('Category not found.', 404)
    if fetch_one('SELECT 1 FROM events WHERE category_id = %s LIMIT 1', (category_id,)):
        raise APIError('Cannot delete a category that has events assigned to it.', 409)
    execute_query('DELETE FROM categories WHERE category_id = %s', (category_id,))
    return {'message': 'Category deleted successfully.'}, 200


def _optional_arg(name: str) -> int | None:
    raw = request.args.get(name)
    if raw in (None, ''):
        return None
    return parse_int(raw, name, 1)
