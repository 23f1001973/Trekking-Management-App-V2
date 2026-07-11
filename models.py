from datetime import datetime
from werkzeug.security import generate_password_hash
from database import db

# Single source of truth for the trek status lifecycle, so admin_routes.py
# and staff_routes.py both validate against the same list instead of
# duplicating (and potentially disagreeing on) it.
#
#   Pending   -> just created by Admin, not visible/bookable yet
#   Open      -> published, visible in trekkers' Browse tab, bookable
#   Closed    -> booking window closed, trek hasn't started yet
#   Ongoing   -> trek is currently happening
#   Completed -> trek has finished
#
# Normal flow: Pending -> Open -> Closed -> Ongoing -> Completed
# (Admin publishes Pending->Open; Staff manages the rest once it's Open.)
TREK_STATUSES = ['Pending', 'Open', 'Closed', 'Ongoing', 'Completed']

def complete_bookings_for_trek(trek):
    """
    When a trek is marked 'Completed', every active ('Booked') booking
    for it should also become 'Completed' — this is what satisfies the
    spec's "Maintain trek booking statuses (Booked / Cancelled /
    Completed)" requirement. Called from both admin_routes.py and
    staff_routes.py whenever a trek's status is set to 'Completed',
    so it behaves the same regardless of who completed the trek.

    Does NOT touch bookings that are already 'Cancelled' — a trekker
    who cancelled didn't go on the trek, so their booking correctly
    stays Cancelled, not Completed.
    """
    for booking in trek.bookings:
        if booking.status == 'Booked':
            booking.status = 'Completed'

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

    staff_profile = db.relationship(
        'StaffProfile',
        backref='user',
        uselist=False,
        cascade='all, delete-orphan'
    )

    bookings = db.relationship(
        'Booking',
        backref='user',
        foreign_keys='Booking.user_id',
        cascade='all, delete-orphan'
    )

    assigned_treks = db.relationship(
        'Trek',
        backref='assigned_staff',
        foreign_keys='Trek.assigned_staff_id'
    )

    def __repr__(self):
        return f'<User {self.username} ({self.role})>'


class StaffProfile(db.Model):
    __tablename__ = 'staff_profiles'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)
    contact_details = db.Column(db.String(255))
    status = db.Column(db.String(50), default='Active')

    def __repr__(self):
        return f'<StaffProfile user_id={self.user_id}>'


class Trek(db.Model):
    __tablename__ = 'treks'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    location = db.Column(db.String(150), nullable=False)
    difficulty = db.Column(db.String(20), nullable=False)
    duration_days = db.Column(db.Integer, nullable=False)
    available_slots = db.Column(db.Integer, nullable=False)
    assigned_staff_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    status = db.Column(db.String(20), nullable=False, default='Pending')
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    description = db.Column(db.Text)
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
    status = db.Column(db.String(20), nullable=False, default='Booked')
    payment_status = db.Column(db.String(10), nullable=False, default='NA')
    amount_paid = db.Column(db.Float, nullable=False, default=0.0)
    payment_date = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Booking user_id={self.user_id} trek_id={self.trek_id} status={self.status}>'


ADMIN_EMAIL = "admin@tms.local"
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"


def seed_admin():
    existing = User.query.filter_by(role='admin').first()
    if existing:
        print(f"❗ Admin already exists: {existing.username} ({existing.email})")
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
    with app.app_context():
        db.create_all()
        seed_admin()