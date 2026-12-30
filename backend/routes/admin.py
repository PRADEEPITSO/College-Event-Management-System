from flask import Blueprint

from controllers import admin_controller as ac
from controllers import admin_management_controller as amc

admin_bp = Blueprint('admin', __name__)

# Dashboard
admin_bp.get('/dashboard/stats')(ac.dashboard_stats)

# Students
admin_bp.get('/students')(ac.list_students)
admin_bp.get('/students/<int:student_id>')(ac.get_student)
admin_bp.post('/students')(ac.create_student)
admin_bp.put('/students/<int:student_id>')(ac.update_student)
admin_bp.delete('/students/<int:student_id>')(ac.delete_student)

# Events
admin_bp.get('/events')(ac.list_events)
admin_bp.get('/events/<int:event_id>')(ac.get_event)
admin_bp.post('/events')(ac.create_event)
admin_bp.put('/events/<int:event_id>')(ac.update_event)
admin_bp.delete('/events/<int:event_id>')(ac.delete_event)
admin_bp.patch('/events/<int:event_id>/publish')(ac.toggle_publish)

# Categories
admin_bp.get('/categories')(ac.list_categories)
admin_bp.post('/categories')(ac.create_category)
admin_bp.put('/categories/<int:category_id>')(ac.update_category)
admin_bp.delete('/categories/<int:category_id>')(ac.delete_category)

# Registrations
admin_bp.get('/registrations')(amc.list_registrations)
admin_bp.put('/registrations/<int:registration_id>')(amc.update_registration)
admin_bp.delete('/registrations/<int:registration_id>')(amc.delete_registration)

# Attendance
admin_bp.get('/attendance')(amc.list_attendance)
admin_bp.post('/attendance/mark')(amc.mark_attendance)
admin_bp.post('/attendance/bulk')(amc.bulk_mark_attendance)

# Reports
admin_bp.get('/reports/summary')(amc.report_summary)
admin_bp.get('/reports/registrations.csv')(amc.report_registrations_csv)
admin_bp.get('/reports/attendance.csv')(amc.report_attendance_csv)
admin_bp.get('/reports/events.csv')(amc.report_events_csv)

# Profile
admin_bp.get('/profile')(amc.get_profile)
admin_bp.put('/profile')(amc.update_profile)
