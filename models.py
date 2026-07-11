from datetime import datetime
from werkzeug.security import generate_password_hash
from database import db


class User(db.Model):
    """
    Unified user model for all three roles: admin, staff, user.
    A single table keeps auth simple (one login endpoint checks one table)
    while `role` decides what a token-holder is allowed to do.
    """
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    # 'admin' | 'staff' | 'user'
    role = db.Column(db.String(20), nullable=False, default='user')

    # Used for both "deactivate" and "blacklist" — spec treats these
    # as the same effective state (account locked out).
    is_active = db.Column(db.Boolean, default=True, nullable=False)

    full_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20))

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # One-to-one link to staff-only details. Only populated when role='staff'.
    staff_profile = db.relationship(
        'StaffProfile',
        backref='user',
        uselist=False,
        cascade='all, delete-orphan'
    )

    # Treks this user has booked (role='user')
    bookings = db.relationship(
        'Booking',
        backref='user',
        foreign_keys='Booking.user_id',
        cascade='all, delete-orphan'
    )

    # Treks this user is assigned to manage (role='staff')
    assigned_treks = db.relationship(
        'Trek',
        backref='assigned_staff',
        foreign_keys='Trek.assigned_staff_id'
    )

    def __repr__(self):
        return f'<User {self.username} ({self.role})>'


class StaffProfile(db.Model):
    """
    Extra details that only apply to staff members.
    Kept separate from User so the User table stays uniform across roles;
    this table simply doesn't have a row for admins/regular users.
    """
    __tablename__ = 'staff_profiles'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)

    contact_details = db.Column(db.String(255))

    # Free-text staff status field (spec: "Staff Profile: Status").
    # e.g. 'Active', 'On Leave' — distinct from User.is_active which
    # controls login access.
    status = db.Column(db.String(50), default='Active')

    def __repr__(self):
        return f'<StaffProfile user_id={self.user_id}>'


class Trek(db.Model):
    __tablename__ = 'treks'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    location = db.Column(db.String(150), nullable=False)

    # 'Easy' | 'Moderate' | 'Hard'
    difficulty = db.Column(db.String(20), nullable=False)

    duration_days = db.Column(db.Integer, nullable=False)
    available_slots = db.Column(db.Integer, nullable=False)

    assigned_staff_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)

    # 'Pending' | 'Approved' | 'Open' | 'Closed' | 'Completed'
    status = db.Column(db.String(20), nullable=False, default='Pending')

    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    description = db.Column(db.Text)

    # Extra field used for the dummy payment simulation.
    price = db.Column(db.Float, nullable=False, default=0.0)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    bookings = db.relationship(
        'Booking',
        backref='trek',
        cascade='all, delete-orphan'
    )

    def __repr__(self):
        return f'<Trek {self.name} ({self.status})>'


class Booking(db.Model):
    __tablename__ = 'bookings'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    trek_id = db.Column(db.Integer, db.ForeignKey('treks.id'), nullable=False)

    booking_date = db.Column(db.DateTime, default=datetime.utcnow)

    # 'Booked' | 'Cancelled' | 'Completed'
    status = db.Column(db.String(20), nullable=False, default='Booked')

    # Dummy payment simulation fields (no real gateway).
    # 'NA' | 'Paid'
    payment_status = db.Column(db.String(10), nullable=False, default='NA')
    amount_paid = db.Column(db.Float, nullable=False, default=0.0)
    payment_date = db.Column(db.DateTime, nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Booking user_id={self.user_id} trek_id={self.trek_id} status={self.status}>'


# ----------------- DB INITIALIZATION -----------------
#
# These helpers only ever get *called* from app.py, inside an active
# app context (db.init_app(app) must already have run). They never
# import app.py themselves, which is what keeps this a one-way import
# chain: app.py -> models.py -> database.py, with no cycle back.

# NOTE: change this password before final submission — it's a fixed
# constant here since this only runs once, on first app startup,
# before any real config/env layer is needed for it.
ADMIN_EMAIL = "admin@tms.local"
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"


def seed_admin():
    """Create the single Admin user if one doesn't already exist."""
    existing = User.query.filter_by(role='admin').first()
    if existing:
        print(f"ℹ️ Admin already exists: {existing.username} ({existing.email})")
        return

    admin = User(
        username=ADMIN_USERNAME,
        email=ADMIN_EMAIL,
        password_hash=generate_password_hash(ADMIN_PASSWORD),
        role='admin',
        full_name='System Admin',
        is_active=True,
    )
    db.session.add(admin)
    db.session.commit()
    print(f"✅ Admin created: {ADMIN_USERNAME} / {ADMIN_PASSWORD}")


def initialize_db(app):
    """
    Create all tables and seed the admin user.
    Call this once from app.py, right after db.init_app(app), e.g.:

        db.init_app(app)
        initialize_db(app)
    """
    with app.app_context():
        db.create_all()
        seed_admin()