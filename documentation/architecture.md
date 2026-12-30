# Architecture & Database Notes — Phase 1

## Application Layers

```
Browser (React + Vite, port 5173)
        │  Axios + Bearer JWT, JSON
        ▼
Flask REST API (port 5000)
  routes/        HTTP endpoints, request parsing
  middleware/    JWT verification, role-based access control
  controllers/   business rules & validation
  models/        data access / query helpers
  database.py    MySQL connection + parameterized query helpers
  config.py      environment-driven configuration
        │  mysql-connector-python (parameterized queries)
        ▼
MySQL 8: college_event_management
```

## Entity Relationships

- `departments` 1 ── N `students` (RESTRICT delete)
- `admins` 1 ── N `events` (`created_by`, SET NULL on delete)
- `categories` 1 ── N `events` (RESTRICT delete)
- `students` N ── N `events` resolved through `registrations` with `UNIQUE (student_id, event_id)`
- `registrations` 1 ── 0..1 `attendance` (`UNIQUE registration_id`)
- `registrations` 1 ── 0..1 `event_feedback` (`UNIQUE registration_id`)

## Key Constraints

- `students.email` and `students.roll_number` are UNIQUE; `admins.email` is UNIQUE.
- `events.capacity > 0` and `events.registration_deadline <= events.event_date`.
- `event_feedback.rating BETWEEN 1 AND 5`.
- `registrations.status` is `confirmed` or `cancelled`; `attendance.status` is `present` or `absent`.
- All tables have `created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`.

## Registration Business Rules (enforced in Phase 2 API)

1. Event must exist and `is_published = 1`.
2. Current time must be before `registration_deadline`.
3. Count of `confirmed` registrations must be below `capacity`.
4. No duplicate active registration: `UNIQUE (student_id, event_id)` plus re-activation of a cancelled row on re-register.
5. Only authenticated `student` role may register; only `admin` may manage events, attendance and reports.

## Authentication

- Login returns a signed JWT containing `sub` (user id), `role` (`admin` or `student`), `name`, and `exp`.
- `Authorization: Bearer <token>` header is attached by the Axios request interceptor.
- Role checks happen server-side in `middleware/` before any protected handler runs.
