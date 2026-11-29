# ReserveHub – Room Reservation Management System

**Course:** SE3002 – Software Quality Engineering (Assignment 3)  
**Scope:** Backend-Only REST API (Python + Flask + MySQL)

---

## 1. Project Introduction

**ReserveHub** is a backend-only RESTful API service for managing room reservations across an organization or campus. It supports customer registration, JWT-based authentication, room discovery and availability checking, conflict-free reservation booking, and administrative management with full status audit logging.

## 2. Application Objectives

- Provide a secure, role-based backend for **Customers** and **Administrators**.
- Enforce strict reservation business rules (operating hours, capacity limits, past-date rejection, overlap prevention with row-level locking).
- Maintain a complete audit trail of reservation status transitions in `reservation_logs`.
- Support white-box, black-box, API (Postman), and performance (JMeter) testing.

## 3. Features

- **Customer:** Register, login, logout (token revocation), view profile, browse/search/filter active rooms, check room availability, create reservations, view own reservations, and cancel eligible reservations.
- **Administrator:** Login, manage rooms (create, update, activate/deactivate, delete), manage users (list, view, activate/deactivate, delete), manage reservations (filter, approve, reject, cancel, complete), and view system statistics.

## 4. Technology Stack

- **Backend:** Python 3, Flask, Flask-SQLAlchemy, Flask-Migrate, Flask-JWT-Extended, Flask-CORS, Werkzeug, python-dotenv
- **Database:** MySQL 8.0+, SQLAlchemy ORM, MySQL Connector/Python
- **Testing & QA Tools:** pytest, pytest-flask, Postman, Apache JMeter

## 5. Database Design

Defined in `app/models.py` and `database/schema.sql`:

| Table | Purpose |
|---|---|
| `users` | Customer and administrator accounts (`id`, `name`, `email`, `password_hash`, `role`, `is_active`, timestamps) |
| `rooms` | Reservable rooms (`id`, `room_name`, `room_number`, `room_type`, `location`, `capacity`, `opening_time`, `closing_time`, `status`, timestamps) |
| `reservations` | Bookings (`id`, `user_id`, `room_id`, `reservation_date`, `start_time`, `end_time`, `attendees`, `purpose`, `status`, timestamps) |
| `reservation_logs` | Audit log of every status transition (`id`, `reservation_id`, `old_status`, `new_status`, `changed_by`, `remarks`, `created_at`) |
| `token_blocklist` | Revoked JWT identifiers (`jti`) for logout support |

## 6. Prerequisites

- Windows 10/11 with PowerShell
- Python 3.10+
- MySQL Server 8.0+
- Git
- (Optional) Postman and Apache JMeter 5.6+

## 7. Python Installation Instructions

Verify Python is installed:

```powershell
python --version
```

## 8. Virtual Environment Creation

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

## 9. Dependency Installation

```powershell
pip install --upgrade pip
pip install -r requirements.txt
```

## 10. MySQL Database Setup

Run the schema script in MySQL to create both `reservehub_db` and `reservehub_test_db`:

```powershell
mysql -u root -p < database\schema.sql
```

## 11. Environment Variable Configuration

Copy `.env.example` to `.env` and update your MySQL password and secret keys:

```powershell
Copy-Item .env.example .env
```

## 12. Database Migration and Initialization

```powershell
$env:FLASK_APP = "run.py"
flask db init
flask db migrate -m "Initial schema"
flask db upgrade
```

*(If `flask db init` has already been run or you created tables via `schema.sql`, you can proceed directly to seeding.)*

## 13. Seed Script Execution

Creates 1 administrator (from `ADMIN_*` env vars), 2 sample customers, and 8 sample rooms:

```powershell
python database\seed.py
```

## 14. Starting the Flask Server

```powershell
python run.py
```

The API will listen on `http://127.0.0.1:5000`. Verify health at `GET http://127.0.0.1:5000/api/health`.

## 15. API Documentation

All endpoints are prefixed with `/api`.

### Authentication
- `POST /api/auth/register` — Register customer
- `POST /api/auth/login` — Login (customer or admin)
- `GET /api/auth/me` — Get current user profile (Bearer token)
- `POST /api/auth/logout` — Revoke current JWT token (Bearer token)

### Rooms
- `GET /api/rooms` — List rooms (`search`, `room_type`, `location`, `min_capacity`, `max_capacity`, `date`, `start_time`, `end_time`, `page`, `per_page`)
- `GET /api/rooms/{id}` — Get room details
- `GET /api/rooms/{id}/availability` — Check availability (`date`, optional `start_time`, `end_time`)
- `POST /api/rooms` — Create room (Admin)
- `PUT /api/rooms/{id}` — Update room (Admin)
- `PATCH /api/rooms/{id}/status` — Activate/deactivate room (Admin)
- `DELETE /api/rooms/{id}` — Delete room (Admin)

### Reservations
- `POST /api/reservations` — Create reservation (Customer/Admin)
- `GET /api/reservations` — List current user's reservations
- `GET /api/reservations/{id}` — Get reservation details and logs
- `PATCH /api/reservations/{id}/cancel` — Cancel own eligible reservation

### Admin & Statistics
- `GET /api/admin/reservations` — List all reservations (`status`, `date`, `room_id`, `user_id`)
- `PATCH /api/admin/reservations/{id}/status` — Update status (`Confirmed`, `Rejected`, `Cancelled`, `Completed`)
- `GET /api/admin/users` — List all users
- `GET /api/admin/users/{id}` — Get user details
- `PATCH /api/admin/users/{id}/status` — Activate/deactivate user
- `DELETE /api/admin/users/{id}` — Delete user where permitted
- `GET /api/admin/statistics` — System-wide room, customer, and reservation statistics

## 16. Example API Requests

```powershell
# Login
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:5000/api/auth/login" `
  -ContentType "application/json" `
  -Body '{"email":"alice@reservehub.local","password":"Customer@123"}'
```

## 17. Pytest Execution

Ensure `reservehub_test_db` exists in MySQL and `.env` has valid `DB_USER` / `DB_PASSWORD`, then run:

```powershell
pytest -v
```

## 18. Postman Collection Import

1. Open Postman.
2. Import `postman/ReserveHub_API_Tests.json`.
3. Import `postman/ReserveHub_Environment.json` and select **ReserveHub Local Environment**.
4. Ensure the Flask server is running and execute the collection via **Collection Runner**.

## 19. JMeter Execution

1. Open Apache JMeter and load `jmeter/ReserveHub_Load_Test.jmx`.
2. Ensure the Flask server is running on `http://127.0.0.1:5000`.
3. **Configuration A (5 users, 5s ramp-up, 10 loops):** Enabled by default. Run in GUI or CLI:
   ```powershell
   jmeter -n -t jmeter\ReserveHub_Load_Test.jmx -l reports\config_a_results.jtl
   ```
4. **Configuration B (20 users, 5s ramp-up, 10 loops):** Disable Configuration A and enable Configuration B in the `.jmx` plan, then run:
   ```powershell
   jmeter -n -t jmeter\ReserveHub_Load_Test.jmx -l reports\config_b_results.jtl
   ```

## 20. GitHub Collaboration Instructions

```powershell
git checkout -b feature/your-feature-name
git add .
git commit -m "Describe your change"
git push -u origin feature/your-feature-name
```
