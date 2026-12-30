from flask import Blueprint

from controllers import auth_controller

auth_bp = Blueprint('auth', __name__)

auth_bp.post('/admin/login')(auth_controller.admin_login)
auth_bp.post('/student/login')(auth_controller.student_login)
auth_bp.post('/student/register')(auth_controller.student_register)
auth_bp.get('/me')(auth_controller.me)
