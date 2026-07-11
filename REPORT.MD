# App Dev II — Project Report
### TrekMate — Trekking Management Application

---

## 1. Student Details

| | |
|---|---|
| **Name** | Utkarsh Singh |
| **Roll Number** | 23f1001973 |
| **Email** | 23f1001973@ds.study.iitm.ac.in |

---

## 2. Project Details

**Project Title:** TrekMate — Trekking Management Application

**Problem Statement:** Build a role-based web application for
managing organized trekking expeditions, supporting three distinct
roles — Admin, Trek Staff, and Trekkers (Users) — each with a
different scope of access and functionality, backed by asynchronous
background jobs and API caching.

**Approach:** The backend was built with Flask, using a single
unified User model with a role field to keep authentication and
role-based access control simple and centralized, enforced via custom
JWT decorators (`token_required`, `role_required`) rather than a
heavier auth library. Each role's routes are separated into their own
Flask Blueprint (auth, admin, staff, user), with staff-scoped and
user-scoped endpoints explicitly filtering queries by the requester's
identity — not just checking role — so a staff member can never view
or modify another staff member's assigned treks, and a trekker can
never see another trekker's bookings. The frontend uses Vue 2 with
Vue Router 3, loaded directly via CDN with no build step, keeping the
deployment footprint minimal. Background jobs (daily trek reminders,
a monthly admin report, and asynchronous CSV export of booking
history) run via Celery workers backed by Redis, with email delivered
through a local MailHog SMTP server for development. A single
admin-dashboard endpoint is cached via Flask-Caching (Redis-backed)
with both a time-based expiry and explicit invalidation on booking
creation, to demonstrate a correct cache-invalidation policy without
over-engineering the caching layer.

---

## 3. AI/LLM Declaration

I used Claude (Anthropic) for Bootstrap Stying/CSS,Celery-Cahcing, and
debugging environment setup - WSL, Redis, MailHog, Celery. I
directed the overall design , such as choosing plain JWT over Flask-Security, or the trek
status lifecycle, and personally ran, tested, and debugged every
milestone on my own machine.

**Estimated extent of AI/LLM use: `20–25%`** — of the code was
AI-generated under my direction; environment setup, testing,
debugging of runtime issues, and key architectural decisions were
done by me.

> ⚠️ I can make sure this percentage reflects my own honest assessment,
> and that i can explain any part of the submitted code if asked in
> the viva — usage of AI/LLM is only credited if i can demonstrate
> basic understanding of the code submitted.

---

## 4. Frameworks and Libraries Used

| Technology / Library | Purpose |
|---|---|
| Flask | Core backend web framework |
| Flask-SQLAlchemy | ORM for the SQLite database |
| PyJWT | JSON Web Token generation/verification for authentication |
| Vue 2 + Vue Router 3 | Frontend SPA framework (via CDN, no build step) |
| Bootstrap 5 | Frontend styling and layout |
| Celery | Asynchronous background task queue |
| Redis | Message broker + result backend for Celery; cache backend |
| Flask-Caching | Redis-backed API response caching |
| MailHog | Local fake SMTP server for development email testing |
| python-dotenv | Environment variable / secret management |
| Werkzeug (security) | Password hashing |

---

## 5. ER Diagram

Four tables: **User** (unified — admin/staff/user roles),
**StaffProfile** (one-to-one with User, staff-only details), **Trek**,
and **Booking** (many-to-one with both User and Trek).

![ER diagram](er_diagram.png)

**User**
- id (PK), username, email (unique), password_hash, role, is_active, full_name, phone, created_at

**StaffProfile**
- id (PK), user_id (FK → User), contact_details, status

**Trek**
- id (PK), name, location, difficulty, duration_days, available_slots, assigned_staff_id (FK → User), status, start_date, end_date, description, price, created_at

**Booking**
- id (PK), user_id (FK → User), trek_id (FK → Trek), booking_date, status, payment_status, amount_paid, payment_date, created_at

**Relationships:**
- User 1 — 0..1 StaffProfile
- User 1 — * Booking
- User 1 — * Trek (as assigned staff)
- Trek 1 — * Booking

---

## 6. API Resource Endpoints

### Auth — `/api`
| Method | Endpoint | Description |
|---|---|---|
| POST | /register | Trekker self-registration |
| POST | /login | Login for all roles, issues JWT |

### Admin — `/api/admin`
| Method | Endpoint | Description |
|---|---|---|
| GET | /dashboard | Stats: treks, users, staff, bookings, revenue (cached) |
| GET | /treks | List/search all treks |
| POST | /treks | Create a trek |
| PUT | /treks/\<id\> | Update a trek |
| DELETE | /treks/\<id\> | Delete a trek |
| PUT | /treks/\<id\>/assign-staff | Assign staff to a trek |
| GET | /staff | List/search staff |
| POST | /staff | Create a staff account |
| PUT | /staff/\<id\> | Update staff details |
| GET | /users | List/search trekkers |
| PUT | /users/\<id\>/toggle-active | Deactivate/reactivate a user or staff |
| GET | /bookings | All booking records |
| POST | /jobs/trigger-daily-reminders | Manually trigger reminder job |
| POST | /jobs/trigger-monthly-report | Manually trigger monthly report job |

### Trek Staff — `/api/staff`
| Method | Endpoint | Description |
|---|---|---|
| GET | /dashboard | Assigned trek count + registered trekkers |
| GET | /treks | List treks assigned to this staff member |
| PUT | /treks/\<id\> | Update slots/status (own trek only) |
| GET | /treks/\<id\>/participants | View registered trekkers (own trek only) |

### Trekker (User) — `/api/user`
| Method | Endpoint | Description |
|---|---|---|
| GET | /profile | Get own profile |
| PUT | /profile | Update own profile |
| GET | /treks | Browse/search/filter open treks |
| POST | /bookings | Book a trek |
| GET | /bookings | Own booking history |
| PUT | /bookings/\<id\>/cancel | Cancel own booking |
| PUT | /bookings/\<id\>/pay | Simulated payment |
| POST | /export-csv | Trigger async CSV export |
| GET | /export-csv/status/\<id\> | Poll export status |
| GET | /export-csv/download/\<file\> | Download own export |

---

## 7. Links

**GitHub Repository:** https://github.com/23f1001973/Trekking-Management-App-V2

**Video Presentation (Drive Link):** `[EDIT: insert your video link
here — must be accessible to "Anyone with the link – Viewer"]`