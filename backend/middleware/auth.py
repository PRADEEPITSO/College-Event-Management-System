from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import g, request

from config import Config
from database import fetch_one
from middleware.errors import APIError


def create_token(user_id: int, role: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        'sub': str(user_id),
        'role': role,
        'iat': now,
        'exp': now + timedelta(hours=Config.JWT_EXPIRATION_HOURS),
    }
    return jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm='HS256')


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, Config.JWT_SECRET_KEY, algorithms=['HS256'])
    except jwt.ExpiredSignatureError:
        raise APIError('Session expired. Please log in again.', 401)
    except jwt.InvalidTokenError:
        raise APIError('Invalid authentication token.', 401)


def _load_authenticated_user():
    header = request.headers.get('Authorization', '')
    if not header.startswith('Bearer '):
        raise APIError('Authentication required.', 401)
    payload = decode_token(header[7:].strip())
    role = payload.get('role')
    try:
        user_id = int(payload.get('sub'))
    except (TypeError, ValueError):
        raise APIError('Invalid authentication token.', 401)

    if role == 'admin':
        user = fetch_one(
            'SELECT admin_id AS id, full_name, email, "admin" AS role, created_at '
            'FROM admins WHERE admin_id = %s', (user_id,)
        )
    elif role == 'student':
        user = fetch_one(
            'SELECT s.student_id AS id, s.student_name AS full_name, s.email, s.roll_number, s.phone, '
            's.department_id, d.department_name AS department_name, s.year_of_study, '
            's.created_at, "student" AS role '
            'FROM students s JOIN departments d ON d.department_id = s.department_id '
            'WHERE s.student_id = %s', (user_id,)
        )
    else:
        raise APIError('Invalid authentication token.', 401)

    if not user:
        raise APIError('Account no longer exists. Please log in again.', 401)
    return user


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        g.current_user = _load_authenticated_user()
        return fn(*args, **kwargs)
    return wrapper


def require_role(role: str):
    def decorator(fn):
        @wraps(fn)
        @require_auth
        def wrapper(*args, **kwargs):
            if g.current_user['role'] != role:
                raise APIError('You do not have permission to access this resource.', 403)
            return fn(*args, **kwargs)
        return wrapper
    return decorator
