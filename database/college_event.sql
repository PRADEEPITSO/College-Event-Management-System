
CREATE DATABASE IF NOT EXISTS college_event_management
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE college_event_management;


CREATE TABLE IF NOT EXISTS admins (
  admin_id      INT AUTO_INCREMENT PRIMARY KEY,
  username      VARCHAR(50)  NOT NULL,
  email         VARCHAR(100) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  full_name     VARCHAR(100) NULL,
  created_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT uq_admins_username UNIQUE (username),
  CONSTRAINT uq_admins_email UNIQUE (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


CREATE TABLE IF NOT EXISTS departments (
  department_id   INT AUTO_INCREMENT PRIMARY KEY,
  department_name VARCHAR(100) NOT NULL,
  created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT uq_departments_name UNIQUE (department_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


CREATE TABLE IF NOT EXISTS students (
  student_id    INT AUTO_INCREMENT PRIMARY KEY,
  roll_number   VARCHAR(30)  NOT NULL,
  student_name  VARCHAR(100) NOT NULL,
  email         VARCHAR(100) NOT NULL,
  phone         VARCHAR(20)  NULL,
  department_id INT NOT NULL,
  year_of_study TINYINT NULL,
  password_hash VARCHAR(255) NOT NULL,
  created_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT uq_students_roll_number UNIQUE (roll_number),
  CONSTRAINT uq_students_email UNIQUE (email),
  CONSTRAINT chk_students_year_of_study CHECK (year_of_study IS NULL OR year_of_study BETWEEN 1 AND 6),
  CONSTRAINT fk_students_department
    FOREIGN KEY (department_id) REFERENCES departments (department_id)
    ON DELETE RESTRICT
    ON UPDATE CASCADE,
  INDEX idx_students_department_id (department_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


CREATE TABLE IF NOT EXISTS categories (
  category_id   INT AUTO_INCREMENT PRIMARY KEY,
  category_name VARCHAR(80) NOT NULL,
  description   TEXT NULL,
  created_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT uq_categories_name UNIQUE (category_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


CREATE TABLE IF NOT EXISTS events (
  event_id              INT AUTO_INCREMENT PRIMARY KEY,
  category_id           INT NOT NULL,
  admin_id              INT NOT NULL,
  event_title           VARCHAR(150) NOT NULL,
  description           TEXT NULL,
  event_date            DATE NOT NULL,
  start_time            TIME NULL,
  end_time              TIME NULL,
  venue                 VARCHAR(150) NULL,
  registration_deadline DATETIME NULL,
  capacity              INT NOT NULL,
  status                ENUM('Draft', 'Published', 'Completed', 'Cancelled') NOT NULL DEFAULT 'Draft',
  created_at            TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at            TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT chk_events_capacity CHECK (capacity > 0),
  CONSTRAINT chk_events_time_window CHECK (
    start_time IS NULL OR end_time IS NULL OR end_time >= start_time
  ),
  CONSTRAINT fk_events_category
    FOREIGN KEY (category_id) REFERENCES categories (category_id)
    ON DELETE RESTRICT
    ON UPDATE CASCADE,
  CONSTRAINT fk_events_admin
    FOREIGN KEY (admin_id) REFERENCES admins (admin_id)
    ON DELETE RESTRICT
    ON UPDATE CASCADE,
  INDEX idx_events_category_id (category_id),
  INDEX idx_events_admin_id (admin_id),
  INDEX idx_events_event_date (event_date),
  INDEX idx_events_status (status),
  INDEX idx_events_registration_deadline (registration_deadline)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


CREATE TABLE IF NOT EXISTS registrations (
  registration_id INT AUTO_INCREMENT PRIMARY KEY,
  student_id      INT NOT NULL,
  event_id        INT NOT NULL,
  registered_at   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  status          ENUM('Registered', 'Cancelled') NOT NULL DEFAULT 'Registered',
  CONSTRAINT uq_registrations_student_event UNIQUE (student_id, event_id),
  CONSTRAINT fk_registrations_student
    FOREIGN KEY (student_id) REFERENCES students (student_id)
    ON DELETE RESTRICT
    ON UPDATE CASCADE,
  CONSTRAINT fk_registrations_event
    FOREIGN KEY (event_id) REFERENCES events (event_id)
    ON DELETE RESTRICT
    ON UPDATE CASCADE,
  -- Note: UNIQUE(student_id, event_id) already indexes student_id as leading column.
  INDEX idx_registrations_event_id (event_id),
  INDEX idx_registrations_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


CREATE TABLE IF NOT EXISTS attendance (
  attendance_id     INT AUTO_INCREMENT PRIMARY KEY,
  registration_id   INT NOT NULL,
  attendance_status ENUM('Present', 'Absent') NOT NULL DEFAULT 'Absent',
  marked_at         TIMESTAMP NULL DEFAULT NULL,
  created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT uq_attendance_registration UNIQUE (registration_id),
  CONSTRAINT fk_attendance_registration
    FOREIGN KEY (registration_id) REFERENCES registrations (registration_id)
    ON DELETE RESTRICT
    ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------
-- Table 8: event_feedback
-- One feedback record per student per event. Rating is limited to
-- 1-5 by CHECK constraint. FKs use RESTRICT to preserve history.
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS event_feedback (
  feedback_id INT AUTO_INCREMENT PRIMARY KEY,
  student_id  INT NOT NULL,
  event_id    INT NOT NULL,
  rating      TINYINT NOT NULL,
  comments    TEXT NULL,
  created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT uq_feedback_student_event UNIQUE (student_id, event_id),
  CONSTRAINT chk_feedback_rating CHECK (rating BETWEEN 1 AND 5),
  CONSTRAINT fk_feedback_student
    FOREIGN KEY (student_id) REFERENCES students (student_id)
    ON DELETE RESTRICT
    ON UPDATE CASCADE,
  CONSTRAINT fk_feedback_event
    FOREIGN KEY (event_id) REFERENCES events (event_id)
    ON DELETE RESTRICT
    ON UPDATE CASCADE,
  -- Note: UNIQUE(student_id, event_id) already indexes student_id as leading column.
  INDEX idx_feedback_event_id (event_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- SAMPLE DATA (realistic, no real personal information)
-- ============================================================

-- Departments
INSERT INTO departments (department_name) VALUES
  ('Computer Science'),
  ('Information Technology'),
  ('Computer Applications'),
  ('Electronics and Communication'),
  ('Commerce')
ON DUPLICATE KEY UPDATE department_name = VALUES(department_name);

-- Categories
INSERT INTO categories (category_name, description) VALUES
  ('Technical',  'Technical talks, coding events, and technology showcases.'),
  ('Cultural',   'Cultural programs, performances, and celebrations.'),
  ('Sports',     'Indoor and outdoor sports competitions and activities.'),
  ('Workshop',   'Hands-on training sessions led by faculty or experts.'),
  ('Seminar',    'Informative sessions and guest lectures.'),
  ('Competition','Contests and competitive events across departments.')
ON DUPLICATE KEY UPDATE
  description = VALUES(description);


INSERT INTO admins (username, email, password_hash, full_name)
VALUES (
  'admin',
  'admin@college.edu',
  '$2b$12$2fUjefvQUyAFPml7101VSuxt7ituI7LDg2f9gdeNlzHPSQVnbqNrS',
  'System Administrator'
)
ON DUPLICATE KEY UPDATE
  full_name = VALUES(full_name);


INSERT INTO events (
  category_id, admin_id, event_title, description, event_date,
  start_time, end_time, venue, registration_deadline, capacity, status
) VALUES
(
  (SELECT category_id FROM categories WHERE category_name = 'Technical'),
  (SELECT admin_id FROM admins WHERE email = 'admin@college.edu'),
  'Tech Symposium 2026',
  'A department-level symposium featuring paper presentations, project demos, and a tech quiz.',
  '2026-09-15', '09:30:00', '16:30:00', 'Main Auditorium',
  '2026-09-13 17:00:00', 200, 'Published'
),
(
  (SELECT category_id FROM categories WHERE category_name = 'Workshop'),
  (SELECT admin_id FROM admins WHERE email = 'admin@college.edu'),
  'Web Development Workshop',
  'Hands-on workshop covering HTML, CSS, JavaScript, and basic React for beginners.',
  '2026-08-20', '10:00:00', '15:00:00', 'Computer Lab 2',
  '2026-08-18 17:00:00', 60, 'Published'
),
(
  (SELECT category_id FROM categories WHERE category_name = 'Cultural'),
  (SELECT admin_id FROM admins WHERE email = 'admin@college.edu'),
  'Annual Cultural Fest',
  'Music, dance, and drama performances celebrating student talent across departments.',
  '2026-10-05', '14:00:00', '19:00:00', 'Open Air Theatre',
  '2026-10-03 17:00:00', 500, 'Draft'
),
(
  (SELECT category_id FROM categories WHERE category_name = 'Sports'),
  (SELECT admin_id FROM admins WHERE email = 'admin@college.edu'),
  'Inter-Department Cricket Tournament',
  'Knockout cricket tournament for department teams. Teams must report 30 minutes before start.',
  '2026-07-25', '08:00:00', '17:00:00', 'College Ground',
  '2026-07-23 17:00:00', 120, 'Published'
),
(
  (SELECT category_id FROM categories WHERE category_name = 'Seminar'),
  (SELECT admin_id FROM admins WHERE email = 'admin@college.edu'),
  'Career Guidance Seminar',
  'Industry experts share guidance on placements, higher studies, and career planning.',
  '2026-08-10', '11:00:00', '13:00:00', 'Seminar Hall A',
  '2026-08-09 17:00:00', 150, 'Published'
);


