"""Shared query fragments and allowed field sets used across controllers."""

EVENT_SELECT = """
    SELECT e.event_id, e.title, e.description, e.category_id, c.name AS category_name,
           e.venue, e.event_date, e.registration_deadline, e.capacity, e.is_published,
           e.image_url, e.created_by, a.full_name AS created_by_name,
           e.created_at, e.updated_at,
           (SELECT COUNT(*) FROM registrations r
            WHERE r.event_id = e.event_id AND r.status = 'confirmed') AS registered_count
    FROM events e
    JOIN categories c ON c.category_id = e.category_id
    LEFT JOIN admins a ON a.admin_id = e.created_by
"""

REGISTRATION_SELECT = """
    SELECT r.registration_id, r.student_id, r.event_id, r.status,
           r.registered_at, r.updated_at,
           s.full_name AS student_name, s.email AS student_email, s.roll_number,
           d.name AS department_name,
           e.title AS event_title, e.event_date, e.venue, e.is_published,
           c.name AS category_name,
           att.status AS attendance_status, att.marked_at,
           (SELECT COUNT(*) FROM event_feedback f WHERE f.registration_id = r.registration_id) AS has_feedback
    FROM registrations r
    JOIN students s ON s.student_id = r.student_id
    JOIN departments d ON d.department_id = s.department_id
    JOIN events e ON e.event_id = r.event_id
    JOIN categories c ON c.category_id = e.category_id
    LEFT JOIN attendance att ON att.registration_id = r.registration_id
"""

STUDENT_SELECT = """
    SELECT s.student_id, s.full_name, s.email, s.roll_number, s.phone,
           s.department_id, d.name AS department_name, d.code AS department_code,
           s.year_of_study, s.created_at, s.updated_at,
           (SELECT COUNT(*) FROM registrations r
            WHERE r.student_id = s.student_id AND r.status = 'confirmed') AS registration_count
    FROM students s
    JOIN departments d ON d.department_id = s.department_id
"""
