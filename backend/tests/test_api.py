"""End-to-end API smoke tests against the real MySQL database.

Run after configuring backend/.env and executing database/college_event.sql:
    cd backend
    python tests/test_api.py
"""
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app  # noqa: E402
from database import execute_query, fetch_one  # noqa: E402

app = create_app()
client = app.test_client()

EMAIL = f'test.student.{int(datetime.now().timestamp())}@college.edu'
ROLL = f'TEST{int(datetime.now().timestamp()) % 100000}'
created = {'student_ids': [], 'event_ids': [], 'category_id': None}
results = []


def check(name, response, expected_status):
    ok = response.status_code == expected_status
    results.append((ok, name, response.status_code, expected_status))
    status = 'PASS' if ok else 'FAIL'
    body = ''
    if not ok:
        body = response.get_data(as_text=True)[:300]
    print(f'{status}  {name}  (got {response.status_code}, expected {expected_status}) {body}')
    return response.get_json(silent=True) or {}


def cleanup():
    for sid in created['student_ids']:
        execute_query(
            'DELETE att FROM attendance att '
            'JOIN registrations r ON r.registration_id = att.registration_id '
            'WHERE r.student_id = %s',
            (sid,),
        )
        execute_query('DELETE FROM event_feedback WHERE student_id = %s', (sid,))
        execute_query('DELETE FROM registrations WHERE student_id = %s', (sid,))
    for eid in created['event_ids']:
        execute_query(
            'DELETE att FROM attendance att '
            'JOIN registrations r ON r.registration_id = att.registration_id '
            'WHERE r.event_id = %s',
            (eid,),
        )
        execute_query('DELETE FROM event_feedback WHERE event_id = %s', (eid,))
        execute_query('DELETE FROM registrations WHERE event_id = %s', (eid,))
        execute_query('DELETE FROM events WHERE event_id = %s', (eid,))
    for sid in created['student_ids']:
        execute_query('DELETE FROM students WHERE student_id = %s', (sid,))
    if created['category_id']:
        execute_query('DELETE FROM categories WHERE category_id = %s', (created['category_id'],))
    print('\nTest records cleaned up.')


def auth_header(token):
    return {'Authorization': f'Bearer {token}'}


def run():
    try:
        # 1. Connectivity and public endpoints
        check('Health check (DB connected)', client.get('/api/health'), 200)
        check('List departments', client.get('/api/departments'), 200)
        check('List categories', client.get('/api/categories'), 200)
        check('List published events', client.get('/api/events'), 200)
        check('Unauthenticated /api/auth/me blocked', client.get('/api/auth/me'), 401)
        check('Unauthenticated admin API blocked', client.get('/api/admin/dashboard/stats'), 401)

        # 2. Admin auth
        admin = check('Admin login', client.post('/api/auth/admin/login', json={
            'email': 'admin@college.edu', 'password': 'Admin@123'
        }), 200)
        at = admin.get('token')
        if not at:
            print('Cannot continue without admin token.')
            return
        ah = auth_header(at)
        check('Admin /api/auth/me', client.get('/api/auth/me', headers=ah), 200)
        check('Admin dashboard stats', client.get('/api/admin/dashboard/stats', headers=ah), 200)
        check('Admin students list', client.get('/api/admin/students', headers=ah), 200)
        check('Admin events list', client.get('/api/admin/events', headers=ah), 200)
        check('Admin registrations list', client.get('/api/admin/registrations', headers=ah), 200)
        check('Admin profile', client.get('/api/admin/profile', headers=ah), 200)

        # 3. Student self-registration & auth
        dept = fetch_one('SELECT department_id FROM departments LIMIT 1')
        reg = check('Student direct registration (no approval)', client.post('/api/auth/student/register', json={
            'full_name': 'Test Student', 'email': EMAIL, 'roll_number': ROLL,
            'password': 'Student@123', 'department_id': dept['department_id'],
            'phone': '9876543210', 'year_of_study': 2,
        }), 201)
        if reg.get('user'):
            created['student_ids'].append(reg['user']['id'])
        st = reg.get('token')
        sh = auth_header(st)
        check('Duplicate student email rejected', client.post('/api/auth/student/register', json={
            'full_name': 'Another', 'email': EMAIL, 'roll_number': ROLL + 'X',
            'password': 'Student@123', 'department_id': dept['department_id'],
        }), 409)
        check('Student login', client.post('/api/auth/student/login', json={
            'email': EMAIL, 'password': 'Student@123'
        }), 200)
        check('Student blocked from admin API', client.get('/api/admin/dashboard/stats', headers=sh), 403)
        check('Admin blocked from student API', client.get('/api/student/profile', headers=ah), 403)
        check('Student profile GET', client.get('/api/student/profile', headers=sh), 200)
        check('Student profile PUT', client.put('/api/student/profile', headers=sh, json={
            'full_name': 'Test Student Updated', 'phone': '9876543211'
        }), 200)

        # 4. Category + Event creation by admin
        cat = check('Admin create category', client.post('/api/admin/categories', headers=ah, json={
            'name': f'TestCat{int(datetime.now().timestamp()) % 10000}', 'description': 'Temporary test category'
        }), 201)
        cid = cat.get('category', {}).get('category_id')
        created['category_id'] = cid
        future = datetime.now() + timedelta(days=10)
        deadline = datetime.now() + timedelta(days=5)
        ev = check('Admin create event', client.post('/api/admin/events', headers=ah, json={
            'title': 'Smoke Test Event', 'description': 'Temporary event for API verification',
            'category_id': cid, 'venue': 'Test Hall',
            'event_date': future.strftime('%Y-%m-%dT%H:%M'),
            'registration_deadline': deadline.strftime('%Y-%m-%dT%H:%M'),
            'capacity': 1, 'is_published': True,
        }), 201)
        eid = ev.get('event', {}).get('event_id')
        if eid:
            created['event_ids'].append(eid)
        check('Public event details', client.get(f'/api/events/{eid}'), 200)

        # 5. Registration rules
        reg1 = check('Student registers for published event', client.post(f'/api/student/events/{eid}/register', headers=sh), 201)
        check('Duplicate registration prevented', client.post(f'/api/student/events/{eid}/register', headers=sh), 409)

        # second student to verify capacity limit
        reg2 = check('Create second student', client.post('/api/auth/student/register', json={
            'full_name': 'Second Student', 'email': 'second.' + EMAIL, 'roll_number': ROLL + '2',
            'password': 'Student@123', 'department_id': dept['department_id'],
        }), 201)
        if reg2.get('user'):
            created['student_ids'].append(reg2['user']['id'])
        sh2 = auth_header(reg2.get('token'))
        check('Capacity limit enforced', client.post(f'/api/student/events/{eid}/register', headers=sh2), 400)
        check('Student my registrations', client.get('/api/student/registrations', headers=sh), 200)

        # 6. Attendance, reports, feedback
        rid = reg1.get('registration', {}).get('registration_id')
        check('Admin mark attendance', client.post('/api/admin/attendance/mark', headers=ah, json={
            'registration_id': rid, 'status': 'present'
        }), 200)
        check('Admin attendance list', client.get('/api/admin/attendance', headers=ah), 200)
        check('Admin report summary', client.get('/api/admin/reports/summary', headers=ah), 200)
        check('Report CSV registrations', client.get('/api/admin/reports/registrations.csv', headers=ah), 200)
        check('Report CSV attendance', client.get('/api/admin/reports/attendance.csv', headers=ah), 200)
        check('Report CSV events', client.get('/api/admin/reports/events.csv', headers=ah), 200)
        check('Student submit feedback', client.post(f'/api/student/events/{eid}/feedback', headers=sh, json={
            'rating': 5, 'comment': 'Great event'
        }), 201)

        # 7. Cancel + re-register + publish/unpublish
        check('Student cancel registration', client.post(f'/api/student/registrations/{rid}/cancel', headers=sh), 200)
        check('Student re-register after cancel', client.post(f'/api/student/events/{eid}/register', headers=sh), 201)
        check('Admin unpublish event', client.patch(f'/api/admin/events/{eid}/publish', headers=ah, json={'is_published': False}), 200)
        check('Unpublished event hidden from public', client.get(f'/api/events/{eid}'), 404)
        check('Unpublished event registration blocked', client.post(f'/api/student/events/{eid}/register', headers=sh), 403)
        check('Admin publish event', client.patch(f'/api/admin/events/{eid}/publish', headers=ah, json={'is_published': True}), 200)
        check('Admin update event', client.put(f'/api/admin/events/{eid}', headers=ah, json={'capacity': 5}), 200)

        # 8. Deadline enforcement
        past = datetime.now() - timedelta(days=2)
        expired = check('Admin create expired-deadline event', client.post('/api/admin/events', headers=ah, json={
            'title': 'Expired Test Event', 'description': 'Past deadline event for verification',
            'category_id': cid, 'venue': 'Test Hall',
            'event_date': past.strftime('%Y-%m-%dT%H:%M'),
            'registration_deadline': past.strftime('%Y-%m-%dT%H:%M'),
            'capacity': 10, 'is_published': True,
        }), 201)
        expired_id = expired.get('event', {}).get('event_id')
        if expired_id:
            created['event_ids'].append(expired_id)
        check('Past deadline registration blocked', client.post(f'/api/student/events/{expired_id}/register', headers=sh), 400)

        # 9. Admin CRUD cleanup paths
        check('Admin update student', client.put(f'/api/admin/students/{reg["user"]["id"]}', headers=ah, json={'full_name': 'Edited Student'}), 200)
        check('Admin student details', client.get(f'/api/admin/students/{reg["user"]["id"]}', headers=ah), 200)
        check('Admin delete registration', client.delete(f'/api/admin/registrations/{rid}', headers=ah), 200)
        check('Admin update profile', client.put('/api/admin/profile', headers=ah, json={'full_name': 'System Administrator'}), 200)
        check('Admin delete event', client.delete(f'/api/admin/events/{eid}', headers=ah), 200)
        if expired_id:
            check('Admin delete expired-deadline event', client.delete(f'/api/admin/events/{expired_id}', headers=ah), 200)
        check('Admin delete student', client.delete(f'/api/admin/students/{reg["user"]["id"]}', headers=ah), 200)
        check('Admin delete category', client.delete(f'/api/admin/categories/{cid}', headers=ah), 200)
        created['event_ids'].clear()
        created['student_ids'].clear()
        created['category_id'] = None
    finally:
        cleanup()
    passed = sum(1 for r in results if r[0])
    print(f'\nRESULT: {passed}/{len(results)} checks passed')
    return 0 if passed == len(results) else 1


if __name__ == '__main__':
    sys.exit(run())
