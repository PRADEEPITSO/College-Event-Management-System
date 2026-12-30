from flask import Blueprint

from controllers import student_controller

student_bp = Blueprint('student', __name__)

student_bp.get('/profile')(student_controller.get_profile)
student_bp.put('/profile')(student_controller.update_profile)
student_bp.get('/registrations')(student_controller.my_registrations)
student_bp.post('/events/<int:event_id>/register')(student_controller.register_for_event)
student_bp.post('/registrations/<int:registration_id>/cancel')(student_controller.cancel_registration)
student_bp.post('/events/<int:event_id>/feedback')(student_controller.submit_feedback)
