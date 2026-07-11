# Trekking-Management-App-V2
web application that allows Admin, Trek Staff, and Users (Trekkers) to interact with the system based on their roles.

# project statemet link: 
https://docs.google.com/document/d/e/2PACX-1vSabfvSRC1BvxC5eNhzzj6PqBg1ATKq9nH_s_fVwOrG84-JNETkFkwienTgnmoAMSZZT9zsHdNwis4Y/pub

# milestones document link:
https://docs.google.com/document/d/e/2PACX-1vTMf0j9016-ZTK_CKxMDRVVqqYWdcNgx9XzsIQ4ZY0YFFeQyKYBTaIePVc-LDhhfpLw9F0_QaUA6B_A/pub

# viva prep documents:
https://docs.google.com/document/d/e/2PACX-1vTaa0fYHrRdsuQnHfWwXMFm-OBPZo53Yj1ppBFHyj2HTPVSPLTJyidgWCx8pq2HFLSBlWZBePTRcP9u/pub

## Tech Stack
- Backend: Flask, Flask-SQLAlchemy, Flask-Security/JWT (for auth)
- Frontend: VueJS, Bootstrap
- Task Queue: Celery
- Message Broker / Cache: Redis
- Database: SQLite

## Proposed Folder Structure
```
tmsv2/
├── app.py            ← project root, no backend/ wrapper
├── database.py
├── models.py
├── frontend/           ← Vue files go here later
└── instance/            ← auto-created on first run
    └── tms.db
└── README.md
└── howToRun.md
```

## Proposed Data Model
```
User
├── id (PK)
├── username
├── email (unique)
├── password_hash
├── role            → 'admin' | 'staff' | 'user'
├── is_active        → for deactivate/blacklist
├── full_name
├── phone
└── created_at

StaffProfile
├── id (PK)
├── user_id (FK → User)     → one-to-one with User where role='staff'
├── contact_details
└── status                    → matches spec's "Staff Profile: Status"

Trek
├── id (PK)
├── name
├── location
├── difficulty        → 'Easy' | 'Moderate' | 'Hard'
├── duration_days
├── available_slots
├── assigned_staff_id (FK → User, nullable, role='staff')
├── status              → 'Pending' | 'Approved' | 'Open' | 'Closed' | 'Completed'
├── start_date
├── end_date
├── description
└── created_at
└── price

Booking
├── id (PK)
├── user_id (FK → User)
├── trek_id (FK → Trek)
├── booking_date
├── status                → 'Booked' | 'Cancelled' | 'Completed'
├── payment_status          → 'NA' | 'Paid'   (default 'NA')
├── amount_paid              → Float, default 0.0
├── payment_date
└── created_at
```