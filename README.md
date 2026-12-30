# College Event Management System

A full-stack final-year B.Sc. Computer Science project for managing college events, student self-registration, attendance and reports.

## Technology Stack

| Layer | Technologies |
| --- | --- |
| Frontend | React 19, Vite 6, Bootstrap 5 + custom CSS3, Axios, React Router DOM 7, Lucide React, React Toastify |
| Backend | Python 3, Flask 3, Flask-CORS, Flask-Bcrypt (bcrypt), PyJWT, mysql-connector-python, python-dotenv |
| Database | MySQL 8 (collation `utf8mb4_unicode_ci`), MySQL Workbench |

## User Roles (exactly two)

- **Admin** — dashboard statistics, student management, event CRUD & publish/unpublish, category management, registration management, attendance, reports, admin profile.
- **Student** — self-registration (no approval), login, browse/search/filter published events, event details, register/cancel, my registrations, profile. Students go straight to `/events` after login and have no separate dashboard.

Excluded by design: notifications, email notifications, tickets/QR codes, student dashboard, coordinator role, admin approval of student accounts.

## Project Structure

```
College-Event-Management/
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── assets/
│   │   ├── components/
│   │   ├── context/
│   │   ├── layouts/
│   │   ├── pages/{admin,student,public}/
│   │   ├── services/
│   │   ├── utils/
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── .env.example
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── database.py
│   ├── controllers/
│   ├── middleware/
│   ├── models/
│   ├── routes/
│   ├── .env.example
│   └── requirements.txt
├── database/
│   └── college_event.sql
├── documentation/
├── .gitignore
└── README.md
```

## Prerequisites

- **Node.js** 18+ and npm (verified with Node v26 / npm 11)
- **Python** 3.10+ and pip (verified with Python 3.14)
- **MySQL Server 8.0** running on `localhost:3306` and **MySQL Workbench** (or `mysql` CLI)

## Phase 1 — Setup & Verification

### 1. Create the MySQL database

Run the complete schema + sample data script:

```powershell
# Using MySQL CLI
mysql -u root -p < database/college_event.sql

# Or open database/college_event.sql in MySQL Workbench and click Execute (lightning icon)
```

The script creates `college_event_management` with 8 tables: `admins`, `departments`, `students`, `categories`, `events`, `registrations`, `attendance`, `event_feedback`, plus sample departments, categories, events and one hashed admin account:

- Email: `admin@college.edu`
- Default password: `Admin@123` (stored as a bcrypt hash; change it after first login)

No plain-text passwords are stored in the SQL file.

### 2. Configure backend environment variables

```powershell
Copy-Item backend/.env.example backend/.env
```

Edit `backend/.env` and set your real MySQL password and strong secrets:

```ini
SECRET_KEY=your-long-random-secret
JWT_SECRET_KEY=another-long-random-secret
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_root_password
DB_NAME=college_event_management
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
FLASK_DEBUG=1
```

> Never commit `backend/.env`. Database passwords are never sent to or stored in the frontend.

### 3. Install backend dependencies & run Flask

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
cd backend
python app.py
```

Backend listens on `http://localhost:5000`. Check connectivity:

```
GET http://localhost:5000/api/health
→ {"status":"ok","database":"connected","service":"College Event Management API"}
```

### 4. Configure frontend environment & run Vite

```powershell
Copy-Item frontend/.env.example frontend/.env
cd frontend
npm install
npm run dev
```

Frontend listens on `http://localhost:5173`. Production build check: `npm run build`.

## Security Design

- Passwords hashed with **bcrypt** (`Flask-Bcrypt`); no plaintext password storage.
- **JWT bearer tokens** with role claim (`admin` / `student`) and expiry.
- Role-based route guards in React (`ProtectedRoute`) and middleware on the Flask API.
- **Parameterized SQL queries only** (`mysql-connector-python`) to prevent SQL injection.
- Strict server-side validation of events, deadlines, capacity, duplicate registrations and registration status.
- CORS restricted to configured frontend origins.
- Secrets and database credentials loaded from environment variables.

## REST API Reference (complete backend)

All endpoints return JSON and are prefixed with `/api`. Protected routes require `Authorization: Bearer <token>`.

| Group | Method & Path | Access | Description |
| --- | --- | --- | --- |
| System | `GET /health` | Public | Backend + MySQL connectivity |
| Auth | `POST /auth/admin/login`, `POST /auth/student/login`, `POST /auth/student/register`, `GET /auth/me` | Public / Auth | JWT auth & direct student self-registration |
| Public | `GET /departments`, `GET /categories`, `GET /events`, `GET /events/<id>` | Public | Published events, search, category filter, pagination |
| Student | `GET/PUT /student/profile`, `GET /student/registrations`, `POST /student/events/<id>/register`, `POST /student/registrations/<id>/cancel`, `POST /student/events/<id>/feedback` | Student | Profile, registration rules, cancellation, feedback |
| Admin | `GET /admin/dashboard/stats` | Admin | Dashboard counters & chart data |
| Admin | `GET/POST /admin/students`, `GET/PUT/DELETE /admin/students/<id>` | Admin | Student CRUD |
| Admin | `GET/POST /admin/events`, `GET/PUT/DELETE /admin/events/<id>`, `PATCH /admin/events/<id>/publish` | Admin | Event CRUD & publish/unpublish |
| Admin | `GET/POST /admin/categories`, `PUT/DELETE /admin/categories/<id>` | Admin | Category CRUD |
| Admin | `GET /admin/registrations`, `PUT/DELETE /admin/registrations/<id>` | Admin | Registration management |
| Admin | `GET /admin/attendance`, `POST /admin/attendance/mark`, `POST /admin/attendance/bulk` | Admin | Attendance marking |
| Admin | `GET /admin/reports/summary`, `GET /admin/reports/registrations.csv`, `GET /admin/reports/attendance.csv`, `GET /admin/reports/events.csv` | Admin | Reports & CSV downloads |
| Admin | `GET/PUT /admin/profile` | Admin | Admin profile & password change |

**Registration business rules (server-enforced, transactional with `SELECT ... FOR UPDATE`):**
published only · before registration deadline · capacity not reached · no duplicate registration (`UNIQUE (student_id, event_id)`, cancelled rows can be re-activated) · role check prevents students from calling admin APIs.

## API Verification

After configuring `backend/.env` and importing `database/college_event.sql`:

```powershell
cd backend
python tests/test_api.py
```

The smoke suite exercises 40+ real requests (auth, role guards, CRUD, registration rules, attendance, reports, CSV) against MySQL and cleans up its test records.

## Development Phases

- **Phase 1 (complete):** project structure, React + Vite setup, Flask backend + MySQL layer, full SQL schema, environment configuration, README, dependency installation and startup verification.
- **Phase 2 (complete):** complete Flask REST API (42 endpoints), JWT auth + role middleware, validators, transactional registration rules, reports, frontend authentication forms (admin/student login, direct student registration) and student event/profile/registration pages.
- **Phase 3 (pending):** full admin React UI (dashboard, tables, CRUD modals, attendance, reports) connected to the existing APIs.

See `documentation/architecture.md` for schema relationships and design notes.
