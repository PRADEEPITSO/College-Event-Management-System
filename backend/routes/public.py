from flask import Blueprint

from controllers import public_controller

public_bp = Blueprint('public', __name__)

public_bp.get('/departments')(public_controller.list_departments)
public_bp.get('/categories')(public_controller.list_categories)
public_bp.get('/events')(public_controller.list_events)
public_bp.get('/events/<int:event_id>')(public_controller.get_event)
