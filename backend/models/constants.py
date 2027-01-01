"""Shared query fragments and allowed field sets used across controllers."""

EVENT_SELECT = """
    SELECT e.event_id, e.event_title AS title, e.description, e.category_id,
           c.category_name AS name, c.category_name AS category_name,
           e.venue, e.event_date, e.registration_deadline, e.capacity,
           CASE WHEN e.status = 'Published' THEN 1 ELSE 0 END AS is_published,
           NULL AS image_url, e.admin_id AS created_by, a.full_name AS created_by_name,
           e.created_at, e.updated_at,
           (SELECT COUNT(*) FROM registrations r
            WHERE r.event_id = e.event_id AND r.status = 'Registered') AS registered_count
    FROM events e
    JOIN categories c ON c.category_id = e.category_id
    LEFT JOIN admins a ON a.admin_id = e.admin_id
"""

REGISTRATION_SELECT = """
    SELECT r.registration_id, r.student_id, r.event_id,
           CASE WHEN r.status = 'Registered' THEN 'confirmed' ELSE 'cancelled' END AS status,
           r.registered_at, NULL AS updated_at,
           s.student_name AS full_name, s.student_name AS student_name,
           s.email AS student_email, s.roll_number,
           d.department_name AS department_name,
           e.event_title AS event_title, e.event_date, e.venue,
           CASE WHEN e.status = 'Published' THEN 1 ELSE 0 END AS is_published,
           c.category_name AS category_name,
           CASE WHEN att.attendance_status = 'Present' THEN 'present'
                WHEN att.attendance_status = 'Absent' THEN 'absent'
                ELSE NULL END AS attendance_status,
           att.marked_at,
           (SELECT COUNT(*) FROM event_feedback f
            WHERE f.student_id = r.student_id AND f.event_id = r.event_id) AS has_feedback
    FROM registrations r
    JOIN students s ON s.student_id = r.student_id
    JOIN departments d ON d.department_id = s.department_id
    JOIN events e ON e.event_id = r.event_id
    JOIN categories c ON c.category_id = e.category_id
    LEFT JOIN attendance att ON att.registration_id = r.registration_id
"""

STUDENT_SELECT = """
    SELECT s.student_id, s.student_name AS full_name,
           s.student_name AS student_name, s.email, s.roll_number, s.phone,
           s.department_id, d.department_name AS name,
           d.department_name AS department_name, d.department_name AS department_code,
           s.year_of_study, s.created_at, s.updated_at,
           (SELECT COUNT(*) FROM registrations r
            WHERE r.student_id = s.student_id AND r.status = 'Registered') AS registration_count
    FROM students s
    JOIN departments d ON d.department_id = s.department_id
"""
