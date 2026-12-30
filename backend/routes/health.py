from flask import Blueprint, jsonify
from database import fetch_one

health_bp = Blueprint('health', __name__)


@health_bp.get('/health')
def health():
    """Verify backend process and MySQL connectivity."""
    try:
        fetch_one('SELECT 1 AS ok')
        return jsonify({'status': 'ok', 'database': 'connected', 'service': 'College Event Management API'}), 200
    except Exception as exc:
        return jsonify({'status': 'degraded', 'database': 'disconnected', 'detail': str(exc)}), 503
