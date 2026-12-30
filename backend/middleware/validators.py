import re
from datetime import datetime

from flask import request

from middleware.errors import APIError

EMAIL_RE = re.compile(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')
PHONE_RE = re.compile(r'^[0-9+\-\s()]{7,20}$')
ROLL_RE = re.compile(r'^[A-Za-z0-9\-_/]{2,30}$')
DATETIME_FORMATS = ('%Y-%m-%dT%H:%M', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d')


def json_body() -> dict:
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise APIError('Request body must be a valid JSON object.', 400)
    return data


def require_fields(data: dict, *fields: str):
    missing = [f for f in fields if f not in data or data[f] is None or (isinstance(data[f], str) and not data[f].strip())]
    if missing:
        raise APIError('Missing required field(s): ' + ', '.join(missing), 400)


def clean_string(value, field: str, min_len: int = 1, max_len: int = 255) -> str:
    if not isinstance(value, str):
        raise APIError(f'{field} must be a string.', 400)
    text = value.strip()
    if len(text) < min_len or len(text) > max_len:
        raise APIError(f'{field} must be between {min_len} and {max_len} characters.', 400)
    return text


def valid_email(value, field: str = 'email') -> str:
    text = clean_string(value, field, 5, 150).lower()
    if not EMAIL_RE.match(text):
        raise APIError(f'Enter a valid {field}.', 400)
    return text


def valid_password(value, field: str = 'password') -> str:
    if not isinstance(value, str) or len(value) < 8 or len(value) > 128:
        raise APIError(f'{field} must be between 8 and 128 characters.', 400)
    return value


def valid_roll_number(value) -> str:
    text = clean_string(value, 'roll_number', 2, 30)
    if not ROLL_RE.match(text):
        raise APIError('Roll number may contain only letters, numbers, hyphens, underscores and slashes.', 400)
    return text.upper()


def valid_phone(value, field: str = 'phone') -> str | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    text = clean_string(value, field, 7, 20)
    if not PHONE_RE.match(text):
        raise APIError(f'Enter a valid {field}.', 400)
    return text


def parse_int(value, field: str, min_val: int | None = None, max_val: int | None = None) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise APIError(f'{field} must be an integer.', 400)
    if min_val is not None and number < min_val:
        raise APIError(f'{field} must be at least {min_val}.', 400)
    if max_val is not None and number > max_val:
        raise APIError(f'{field} must be at most {max_val}.', 400)
    return number


def parse_bool(value, field: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    if isinstance(value, str) and value.lower() in ('true', '1', 'yes'):
        return True
    if isinstance(value, str) and value.lower() in ('false', '0', 'no'):
        return False
    raise APIError(f'{field} must be a boolean.', 400)


def parse_datetime(value, field: str) -> datetime:
    if not isinstance(value, str):
        raise APIError(f'{field} must be a date/time string.', 400)
    text = value.strip()
    for fmt in DATETIME_FORMATS:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    raise APIError(f'{field} must be a valid date (YYYY-MM-DD or YYYY-MM-DDTHH:MM).', 400)


def pagination_args(max_limit: int = 100) -> tuple[int, int, int]:
    page = max(1, _optional_int('page', 1))
    limit = min(max_limit, max(1, _optional_int('limit', 10)))
    return page, limit, (page - 1) * limit


def _optional_int(name: str, default: int) -> int:
    raw = request.args.get(name)
    if raw is None or raw == '':
        return default
    try:
        return int(raw)
    except ValueError:
        raise APIError(f'{name} must be an integer.', 400)


def optional_int_arg(name: str) -> int | None:
    raw = request.args.get(name)
    if raw is None or raw == '':
        return None
    return _optional_int(name, 0)


def search_arg() -> str:
    return (request.args.get('search') or '').strip()[:100]
