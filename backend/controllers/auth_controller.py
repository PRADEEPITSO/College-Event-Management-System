from flask import g

from extensions import bcrypt
from database import execute_query, fetch_one
from middleware.auth import create_token, require_auth
from middleware.errors import APIError
from middleware.validators import (
    clean_string, json_body, parse_int, require_fields, valid_email,
    valid_password, valid_phone, valid_roll_number,
)
from models.constants import STUDENT_SELECT


def _hash(password: str) -> str:
    return bcrypt.generate_password_hash(password).decode('utf-8')


def _admin_payload(row: dict) -> dict:
    return {
        'id': row['admin_id'],
        'name': row['full_name'],
        'email': row['email'],
        'role': 'admin',
    }


def _student_payload(row: dict) -> dict:
    return {
        'id': row['student_id'],
        'full_name': row['full_name'],
        'name': row['full_name'],
        'email': row['email'],
        'roll_number': row['roll_number'],
        'phone': row['phone'],
        'department_id': row['department_id'],
        'department_name': row['department_name'],
        'year_of_study': row['year_of_study'],
        'role': 'student',
    }


def admin_login():
    data = json_body()
    require_fields(data, 'email', 'password')
    email = valid_email(data['email'])
    password = data['password']
    row = fetch_one('SELECT * FROM admins WHERE email = %s', (email,))
    if not row or not bcrypt.check_password_hash(row['password_hash'], password):
        raise APIError('Invalid email or password.', 401)
    return {
        'message': 'Admin login successful',
        'token': create_token(row['admin_id'], 'admin'),
        'user': _admin_payload(row),
    }, 200


def student_login():
    data = json_body()
    require_fields(data, 'email', 'password')
    email = valid_email(data['email'])
    password = data['password']
    row = fetch_one(
        'SELECT s.*, s.student_name AS full_name, d.department_name AS department_name FROM students s '
        'JOIN departments d ON d.department_id = s.department_id WHERE s.email = %s',
        (email,),
    )
    if not row or not bcrypt.check_password_hash(row['password_hash'], password):
        raise APIError('Invalid email or password.', 401)
    return {
        'message': 'Student login successful',
        'token': create_token(row['student_id'], 'student'),
        'user': _student_payload(row),
    }, 200


def student_register():
    """Direct self-registration; no admin approval required."""
    data = json_body()
    require_fields(data, 'full_name', 'email', 'roll_number', 'password', 'department_id')
    full_name = clean_string(data['full_name'], 'full_name', 2, 120)
    email = valid_email(data['email'])
    roll_number = valid_roll_number(data['roll_number'])
    password = valid_password(data['password'])
    department_id = parse_int(data['department_id'], 'department_id', 1)
    phone = valid_phone(data.get('phone'))
    year_of_study = data.get('year_of_study')
    if year_of_study not in (None, ''):
        year_of_study = parse_int(year_of_study, 'year_of_study', 1, 5)

    if not fetch_one('SELECT 1 FROM departments WHERE department_id = %s', (department_id,)):
        raise APIError('Selected department does not exist.', 400)
    if fetch_one('SELECT 1 FROM students WHERE email = %s', (email,)):
        raise APIError('An account with this email already exists.', 409)
    if fetch_one('SELECT 1 FROM students WHERE roll_number = %s', (roll_number,)):
        raise APIError('An account with this roll number already exists.', 409)

    student_id = execute_query(
        'INSERT INTO students (student_name, email, roll_number, password_hash, phone, department_id, year_of_study) '
        'VALUES (%s, %s, %s, %s, %s, %s, %s)',
        (full_name, email, roll_number, _hash(password), phone, department_id, year_of_study),
    )
    row = fetch_one(f'{STUDENT_SELECT} WHERE s.student_id = %s', (student_id,))
    return {
        'message': 'Registration successful. You can now log in.',
        'token': create_token(student_id, 'student'),
        'user': _student_payload(row),
    }, 201


@require_auth
def me():
    user = dict(g.current_user)
    return {'user': user}, 200
