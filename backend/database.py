from contextlib import contextmanager
from typing import Any, Dict, Iterator, List, Optional, Tuple

import certifi
import mysql.connector

from config import Config


def get_connection():
    """Open a new MySQL connection (SSL for TiDB Cloud)."""
    options = dict(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME,
        charset=Config.DB_CHARSET,
        autocommit=False,
    )
    # Local MySQL does not need these; TiDB Cloud requires SSL
    if Config.DB_HOST not in ('localhost', '127.0.0.1'):
        options.update(
            ssl_ca=certifi.where(),
            ssl_verify_cert=True,
            ssl_verify_identity=True,
        )
    return mysql.connector.connect(**options)


@contextmanager
def db_cursor(commit: bool = False) -> Iterator[Any]:
    """Context manager that safely handles connection/cursor lifecycle."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        yield cursor
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


@contextmanager
def transaction() -> Iterator[Any]:
    """Explicit write transaction: commits on success, rolls back on any exception."""
    with db_cursor(commit=True) as cur:
        yield cur


def fetch_one(query: str, params: Tuple = ()) -> Optional[Dict[str, Any]]:
    with db_cursor() as cur:
        cur.execute(query, params)
        return cur.fetchone()


def fetch_all(query: str, params: Tuple = ()) -> List[Dict[str, Any]]:
    with db_cursor() as cur:
        cur.execute(query, params)
        return cur.fetchall()


def execute_query(query: str, params: Tuple = (), commit: bool = True) -> int:
    with db_cursor(commit=commit) as cur:
        cur.execute(query, params)
        return cur.lastrowid


def paginate(items: List[Dict[str, Any]], total: int, page: int, limit: int) -> Dict[str, Any]:
    return {
        'items': items,
        'total': total,
        'page': page,
        'limit': limit,
        'total_pages': max(1, (total + limit - 1) // limit),
    }