from datetime import datetime

from flask import request

from database import fetch_all, fetch_one, paginate
from middleware.errors import APIError
from middleware.validators import optional_int_arg, pagination_args, search_arg
from models.constants import EVENT_SELECT


def _decorate(events):
    for ev in events:
        ev['is_published'] = bool(ev['is_published'])
        ev['available_seats'] = max(0, ev['capacity'] - ev['registered_count'])
        ev['registration_open'] = bool(
            ev['is_published'] and datetime.now() <= ev['registration_deadline'] and ev['available_seats'] > 0
        )
    return events


def list_departments():
    rows = fetch_all('SELECT department_id, department_name AS name, department_name AS code FROM departments ORDER BY department_name')
    return {'departments': rows}, 200


def list_categories():
    rows = fetch_all(
        'SELECT c.category_id, c.category_name AS name, c.description, c.created_at, '
        "(SELECT COUNT(*) FROM events e WHERE e.category_id = c.category_id AND e.status = 'Published') AS event_count "
        'FROM categories c ORDER BY c.category_name'
    )
    return {'categories': rows}, 200


def list_events():
    page, limit, offset = pagination_args(50)
    search = search_arg()
    category_id = optional_int_arg('category_id')
    upcoming_only = (request.args.get('upcoming') or '').lower() in ('true', '1', 'yes')

    clauses = ["e.status = 'Published'"]
    params = []
    if search:
        clauses.append('(e.event_title LIKE %s OR e.description LIKE %s OR e.venue LIKE %s OR c.category_name LIKE %s)')
        like = f'%{search}%'
        params.extend([like, like, like, like])
    if category_id:
        clauses.append('e.category_id = %s')
        params.append(category_id)
    if upcoming_only:
        clauses.append('e.event_date >= NOW()')

    where = ' AND '.join(clauses)
    total = fetch_one(f'SELECT COUNT(*) AS total FROM events e JOIN categories c ON c.category_id = e.category_id WHERE {where}', tuple(params))['total']
    rows = fetch_all(
        f'{EVENT_SELECT} WHERE {where} ORDER BY e.event_date ASC LIMIT %s OFFSET %s',
        tuple(params + [limit, offset]),
    )
    result = paginate(_decorate(rows), total, page, limit)
    result['events'] = result.pop('items')
    return result, 200


def get_event(event_id: int):
    row = fetch_one(f"{EVENT_SELECT} WHERE e.event_id = %s AND e.status = 'Published'", (event_id,))
    if not row:
        raise APIError('Event not found or not published.', 404)
    return {'event': _decorate([row])[0]}, 200
