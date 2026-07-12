# TrekMate — Trekking Management Application (MAD-II Project)

A web application that allows **Admin**, **Trek Staff**, and **Users
(Trekkers)** to interact with the system based on their roles — built
as part of the Modern Application Development II (MAD-II) course
project.

Admins manage treks, staff, and trekkers system-wide. Trek Staff
manage the specific treks assigned to them. Trekkers browse, book, and
track their trekking history.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend framework | Flask |
| Database ORM | Flask-SQLAlchemy (SQLite) |
| Authentication | PyJWT (JSON Web Tokens) + custom decorators |
| Frontend | Vue 2 + Vue Router 3 (via CDN, no build step) |
| Styling | Bootstrap 5 |
| Background jobs | Celery |
| Message broker / result backend | Redis |
| API response caching | Flask-Caching (Redis-backed) |
| Email (local dev) | MailHog (fake SMTP server) |
| Config | python-dotenv (`.env`) |

No frontend build tooling (no npm/Vite/webpack) — Vue components are
plain JavaScript files loaded via `<script>` tags in `index.html`.

---

## Project Structure

```
tmsv2/
├── app.py                  # App factory, Celery init, beat schedule, static/SPA serving
├── config.py                # Config class — SECRET_KEY, JWT, Redis cache settings (from .env)
├── database.py               # Shared SQLAlchemy `db` instance
├── models.py                  # User, StaffProfile, Trek, Booking + DB init/admin-seed helpers
├── decorators.py               # token_required, role_required (JWT-based auth/RBAC)
│
├── auth_routes.py               # /api/register, /api/login
├── admin_routes.py               # /api/admin/* — dashboard, trek/staff/user CRUD, job triggers
├── staff_routes.py                # /api/staff/* — assigned treks, slot/status updates, participants
├── user_routes.py                  # /api/user/* — browse/search, booking, payment, CSV export, profile
│
├── cache.py                        # Shared Flask-Caching `cache` instance (Redis-backed)
├── celery_config.py                 # Celery broker/backend URLs (Redis)
├── celery_init.py                    # Celery app factory, binds tasks to Flask app context
├── mail.py                            # send_email() via local MailHog SMTP
├── reports.py                          # Business logic: reminders, monthly stats, CSV rows
├── tasks.py                             # Celery tasks: daily reminders, monthly report, CSV export
│
├── templates/
│   └── monthly_report.html               # HTML email template for the admin monthly report
│
├── frontend/
│   └── static/
│       ├── index.html                      # SPA shell — loads Vue/Vue Router + all component scripts
│       ├── auth.js                          # Shared auth helpers (token storage, authenticated fetch)
│       ├── app.js                            # Vue Router setup + route guards
│       ├── images/                             # contains login-bg.jpg and app-bg.jpg as background images
│       └── components/
│           ├── Login.js
│           ├── Register.js
│           ├── Navbar.js
│           ├── AdminDashboard.js
│           ├── StaffDashboard.js
│           └── UserDashboard.js
│
├── requirements.txt
├── .env / .env.example
├── .gitignore
├── README.md
└── howToRun.md                # Full setup + run instructions (WSL, Redis, MailHog, Celery, etc.)
```

`instance/` (SQLite database) and `exports/` (user-generated CSV
files) are created automatically at runtime and are gitignored.

---

## Database Schema

**User** — unified table for all three roles (`role`: `admin` \|
`staff` \| `user`), plus `is_active` for deactivation/blacklisting.
A single Admin account (`admin@tms.local` / seeded on first run) is
created automatically — there is no public admin registration route.

**StaffProfile** — one-to-one with `User` (populated only for staff),
holds `contact_details` and `status`.

**Trek** — name, location, difficulty, duration, slots, price,
`assigned_staff_id`, and lifecycle `status`:
`Pending → Open → Closed → Ongoing → Completed`.

**Booking** — links a `User` to a `Trek`, with its own `status`
(`Booked` / `Cancelled` / `Completed`) and dummy payment fields
(`payment_status`, `amount_paid`, `payment_date`) for the simulated
payment flow.

Full field-level ER diagram: see the project report.

---

## API Endpoints

| Blueprint | Prefix | Routes |
|---|---|---|
| Auth | `/api` | `POST /register`, `POST /login` |
| Admin | `/api/admin` | `/dashboard`, `/treks` (CRUD), `/treks/<id>/assign-staff`, `/staff` (create/list/update), `/users` (list/toggle-active), `/bookings`, `/jobs/trigger-*` |
| Trek Staff | `/api/staff` | `/dashboard`, `/treks` (own only), `/treks/<id>` (update), `/treks/<id>/participants` |
| Trekker | `/api/user` | `/profile`, `/treks` (browse/filter), `/bookings` (create/list/cancel/pay), `/export-csv` (trigger/status/download) |

Full endpoint list with methods and descriptions is in the project
report.

---

## Features by Role

### Admin
- Dashboard: total treks, users, staff, bookings, revenue, breakdowns by status
- Create, update, delete treks
- Create and manage Trek Staff accounts
- Assign staff to treks
- View/search/deactivate users and staff
- View all booking records
- Manually trigger background jobs (daily reminders, monthly report)

### Trek Staff
- Dashboard scoped to their own assigned treks only
- Update available slots and trek status
- View registered participants per trek
- Cannot access or modify another staff member's treks (enforced at the query level, not just role)

### Trekker (User)
- Self-registration and login
- Browse and filter open treks (by difficulty, location, duration)
- Book treks, with duplicate-booking and full-slot prevention
- Simulated payment flow (fake card modal → "Payment Successful")
- Cancel bookings (returns the slot)
- View booking/trekking history
- Update profile
- Export booking history as CSV (asynchronous via Celery, with status-polling and download)

---

## Background Jobs (Celery + Redis)

| Job | Trigger | What it does |
|---|---|---|
| Daily trek reminders | Scheduled (8 AM daily) or manual | Emails trekkers with a booking on a trek starting tomorrow |
| Monthly admin report | Scheduled (1st of month) or manual | Emails Admin: treks conducted, participants, popular treks |
| CSV export | User-triggered | Generates the requesting trekker's booking history as CSV |

## Caching (Redis)

The admin dashboard stats endpoint (`GET /api/admin/dashboard`) is
cached for 30 seconds via Flask-Caching (Redis-backed). The cache is
proactively cleared the moment a new booking is made, so the
dashboard reflects new activity immediately rather than waiting out
the full timeout. See `howToRun.md` for how to observe this directly
via `redis-cli`.

---

## Setup & Running

See **`howToRun.md`** for full step-by-step instructions — covers
WSL setup, virtual environment, Redis, MailHog, and running Flask,
the Celery worker, and Celery Beat.

---

## Demo Video
https://drive.google.com/file/d/11Kt4JCi_RNGTZSLRAxKgHgnYPmExV1YP/view?usp=sharing

## Author

23f1001973.ds.study.iitm.ac.in