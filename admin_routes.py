from datetime import datetime

from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash

from database import db
from cache import cache
from models import User, StaffProfile, Trek, Booking, TREK_STATUSES, complete_bookings_for_trek
from decorators import token_required, role_required

admin_bp = Blueprint('admin', __name__, url_prefix='/api/admin')


def _parse_date(date_str):
    """Convert an incoming 'YYYY-MM-DD' string into a Python date object."""
    return datetime.strptime(date_str, '%Y-%m-%d').date()


# ---------- Dashboard ----------

@admin_bp.route('/dashboard', methods=['GET'])
@token_required
@role_required('admin')
@cache.cached(timeout=30)
def dashboard(current_user):
    """
    The only cached endpoint in the app (Milestone 8). Computing these
    stats runs several queries (counts, sums, group-bys), and admin
    tends to check this repeatedly — so results are cached for 30s.

    Safe to cache with a plain fixed key (no query string, no per-user
    variation needed): there's only one admin, and this endpoint takes
    no filters, so every request for it returns identical data.

    @cache.cached() sits AFTER @token_required/@role_required, not
    before — this matters. If it sat above them, a cache hit would
    skip authentication entirely, serving cached admin data to anyone
    who merely hit the URL. Checked this against several reference
    projects while building this; a few had that exact bug (cache
    decorator placed before the auth check), so this order is a
    deliberate, tested choice, not an accident.
    """
    total_treks = Trek.query.count()
    total_users = User.query.filter_by(role='user').count()
    total_staff = User.query.filter_by(role='staff').count()
    total_bookings = Booking.query.count()
    total_revenue = db.session.query(db.func.sum(Booking.amount_paid)).scalar() or 0.0

    treks_by_status = dict(
        db.session.query(Trek.status, db.func.count(Trek.id)).group_by(Trek.status).all()
    )
    bookings_by_status = dict(
        db.session.query(Booking.status, db.func.count(Booking.id)).group_by(Booking.status).all()
    )

    # ---- Chart data (Milestone: UI polish) ----
    # Kept as simple, separate queries rather than one giant join —
    # each is easy to reason about and explain on its own.

    # Most popular treks by number of bookings (top 5).
    popular_treks = (
        db.session.query(Trek.name, db.func.count(Booking.id).label('cnt'))
        .join(Booking, Booking.trek_id == Trek.id)
        .group_by(Trek.id)
        .order_by(db.desc('cnt'))
        .limit(5)
        .all()
    )

    # Highest-earning treks by total amount actually paid (top 5).
    top_earning_treks = (
        db.session.query(Trek.name, db.func.sum(Booking.amount_paid).label('total'))
        .join(Booking, Booking.trek_id == Trek.id)
        .group_by(Trek.id)
        .order_by(db.desc('total'))
        .limit(5)
        .all()
    )

    # Bookings split by trek difficulty (Easy/Moderate/Hard).
    difficulty_breakdown = dict(
        db.session.query(Trek.difficulty, db.func.count(Booking.id))
        .join(Booking, Booking.trek_id == Trek.id)
        .group_by(Trek.difficulty)
        .all()
    )

    # Bookings per month (YYYY-MM), based on when the booking was made.
    # Used as a simpler stand-in for a full date-wise heatmap — a real
    # calendar heatmap needs an extra charting library beyond Chart.js,
    # and this gives the same "when are trekkers booking" insight with
    # a plain bar chart.
    bookings_by_month_raw = (
        db.session.query(db.func.strftime('%Y-%m', Booking.booking_date), db.func.count(Booking.id))
        .group_by(db.func.strftime('%Y-%m', Booking.booking_date))
        .order_by(db.func.strftime('%Y-%m', Booking.booking_date))
        .all()
    )
    bookings_by_month = dict(bookings_by_month_raw)

    return jsonify({
        'total_treks': total_treks,
        'total_users': total_users,
        'total_staff': total_staff,
        'total_bookings': total_bookings,
        'total_revenue': total_revenue,
        'treks_by_status': treks_by_status,
        'bookings_by_status': bookings_by_status,
        'popular_treks': [{'name': n, 'count': c} for n, c in popular_treks],
        'top_earning_treks': [{'name': n, 'total': total or 0.0} for n, total in top_earning_treks],
        'difficulty_breakdown': difficulty_breakdown,
        'bookings_by_month': bookings_by_month,
    })


# ---------- Trek CRUD ----------

@admin_bp.route('/treks', methods=['GET'])
@token_required
@role_required('admin')
def list_treks(current_user):
    query = Trek.query
    search = request.args.get('q')
    if search:
        query = query.filter(
            db.or_(Trek.name.ilike(f'%{search}%'), Trek.location.ilike(f'%{search}%'))
        )
    treks = query.order_by(Trek.created_at.desc()).all()

    return jsonify([{
        'id': t.id,
        'name': t.name,
        'location': t.location,
        'difficulty': t.difficulty,
        'duration_days': t.duration_days,
        'available_slots': t.available_slots,
        'status': t.status,
        'start_date': t.start_date.isoformat(),
        'end_date': t.end_date.isoformat(),
        'price': t.price,
        'description': t.description,
        'assigned_staff_id': t.assigned_staff_id,
        'assigned_staff_name': t.assigned_staff.full_name if t.assigned_staff else None,
    } for t in treks])


@admin_bp.route('/treks', methods=['POST'])
@token_required
@role_required('admin')
def create_trek(current_user):
    data = request.get_json(silent=True) or {}
    required = ['name', 'location', 'difficulty', 'duration_days', 'available_slots', 'start_date', 'end_date', 'price']
    missing = [f for f in required if data.get(f) in (None, '')]
    if missing:
        return jsonify({'message': f'Missing required field(s): {", ".join(missing)}'}), 400

    try:
        status = data.get('status', 'Pending')
        if status not in TREK_STATUSES:
            return jsonify({'message': f'status must be one of {TREK_STATUSES}'}), 400

        trek = Trek(
            name=data['name'],
            location=data['location'],
            difficulty=data['difficulty'],
            duration_days=int(data['duration_days']),
            available_slots=int(data['available_slots']),
            start_date=_parse_date(data['start_date']),
            end_date=_parse_date(data['end_date']),
            price=float(data['price']),
            description=data.get('description', ''),
            status=status,
        )
    except (ValueError, TypeError) as e:
        return jsonify({'message': f'Invalid field value: {e}'}), 400

    db.session.add(trek)
    db.session.commit()
    return jsonify({'message': 'Trek created', 'id': trek.id}), 201


@admin_bp.route('/treks/<int:trek_id>', methods=['PUT'])
@token_required
@role_required('admin')
def update_trek(current_user, trek_id):
    trek = Trek.query.get(trek_id)
    if not trek:
        return jsonify({'message': 'Trek not found'}), 404

    data = request.get_json(silent=True) or {}
    if 'status' in data and data['status'] not in TREK_STATUSES:
        return jsonify({'message': f'status must be one of {TREK_STATUSES}'}), 400

    for field in ['name', 'location', 'difficulty', 'description', 'status']:
        if field in data:
            setattr(trek, field, data[field])
    for field in ['duration_days', 'available_slots']:
        if field in data:
            setattr(trek, field, int(data[field]))
    if 'price' in data:
        trek.price = float(data['price'])
    if 'start_date' in data:
        trek.start_date = _parse_date(data['start_date'])
    if 'end_date' in data:
        trek.end_date = _parse_date(data['end_date'])

    if trek.status == 'Completed':
        complete_bookings_for_trek(trek)

    db.session.commit()
    return jsonify({'message': 'Trek updated'})


@admin_bp.route('/treks/<int:trek_id>', methods=['DELETE'])
@token_required
@role_required('admin')
def delete_trek(current_user, trek_id):
    trek = Trek.query.get(trek_id)
    if not trek:
        return jsonify({'message': 'Trek not found'}), 404

    db.session.delete(trek)
    db.session.commit()
    return jsonify({'message': 'Trek deleted'})


@admin_bp.route('/treks/<int:trek_id>/assign-staff', methods=['PUT'])
@token_required
@role_required('admin')
def assign_staff(current_user, trek_id):
    trek = Trek.query.get(trek_id)
    if not trek:
        return jsonify({'message': 'Trek not found'}), 404

    data = request.get_json(silent=True) or {}
    staff_id = data.get('staff_id')
    staff = User.query.filter_by(id=staff_id, role='staff').first()
    if not staff:
        return jsonify({'message': 'Staff member not found'}), 404

    trek.assigned_staff_id = staff.id
    db.session.commit()
    return jsonify({'message': f'{staff.full_name} assigned to {trek.name}'})


# ---------- Staff management ----------

@admin_bp.route('/staff', methods=['GET'])
@token_required
@role_required('admin')
def list_staff(current_user):
    query = User.query.filter_by(role='staff')
    search = request.args.get('q')
    if search:
        query = query.filter(
            db.or_(User.full_name.ilike(f'%{search}%'), User.username.ilike(f'%{search}%'))
        )
    staff_members = query.all()

    return jsonify([{
        'id': s.id,
        'username': s.username,
        'email': s.email,
        'full_name': s.full_name,
        'phone': s.phone,
        'is_active': s.is_active,
        'contact_details': s.staff_profile.contact_details if s.staff_profile else None,
        'status': s.staff_profile.status if s.staff_profile else None,
    } for s in staff_members])


@admin_bp.route('/staff', methods=['POST'])
@token_required
@role_required('admin')
def create_staff(current_user):
    """
    Admin-only staff account creation. This is the intended way staff
    get accounts — there is no public staff registration route
    (see Milestone 2 / auth_routes.py).
    """
    data = request.get_json(silent=True) or {}
    required = ['username', 'email', 'password', 'full_name']
    missing = [f for f in required if not data.get(f)]
    if missing:
        return jsonify({'message': f'Missing required field(s): {", ".join(missing)}'}), 400

    if User.query.filter_by(email=data['email']).first():
        return jsonify({'message': 'Email already registered'}), 409

    staff = User(
        username=data['username'],
        email=data['email'],
        password_hash=generate_password_hash(data['password']),
        role='staff',
        full_name=data['full_name'],
        phone=data.get('phone'),
    )
    db.session.add(staff)
    db.session.flush()  # get staff.id before creating StaffProfile

    profile = StaffProfile(
        user_id=staff.id,
        contact_details=data.get('contact_details', ''),
        status='Active',
    )
    db.session.add(profile)
    db.session.commit()

    return jsonify({'message': 'Staff account created', 'id': staff.id}), 201


@admin_bp.route('/staff/<int:staff_id>', methods=['PUT'])
@token_required
@role_required('admin')
def update_staff(current_user, staff_id):
    staff = User.query.filter_by(id=staff_id, role='staff').first()
    if not staff:
        return jsonify({'message': 'Staff member not found'}), 404

    data = request.get_json(silent=True) or {}
    for field in ['full_name', 'phone']:
        if field in data:
            setattr(staff, field, data[field])

    if not staff.staff_profile:
        staff.staff_profile = StaffProfile(user_id=staff.id)
    if 'contact_details' in data:
        staff.staff_profile.contact_details = data['contact_details']
    if 'status' in data:
        staff.staff_profile.status = data['status']

    db.session.commit()
    return jsonify({'message': 'Staff details updated'})


# ---------- User (trekker) management ----------

@admin_bp.route('/users', methods=['GET'])
@token_required
@role_required('admin')
def list_users(current_user):
    query = User.query.filter_by(role='user')
    search = request.args.get('q')
    if search:
        query = query.filter(
            db.or_(User.full_name.ilike(f'%{search}%'), User.username.ilike(f'%{search}%'))
        )
    users = query.all()

    return jsonify([{
        'id': u.id,
        'username': u.username,
        'email': u.email,
        'full_name': u.full_name,
        'phone': u.phone,
        'is_active': u.is_active,
    } for u in users])


@admin_bp.route('/users/<int:user_id>/toggle-active', methods=['PUT'])
@token_required
@role_required('admin')
def toggle_active(current_user, user_id):
    """
    Works for both trekkers and staff (both are rows in the same User
    table). Deliberately blocked for admin accounts — an admin should
    never be able to lock themselves (or another admin) out.
    """
    target = User.query.get(user_id)
    if not target:
        return jsonify({'message': 'User not found'}), 404
    if target.role == 'admin':
        return jsonify({'message': 'Cannot deactivate an admin account'}), 403

    target.is_active = not target.is_active
    db.session.commit()
    return jsonify({'message': 'Status updated', 'is_active': target.is_active})


# ---------- Bookings ----------

@admin_bp.route('/bookings', methods=['GET'])
@token_required
@role_required('admin')
def list_bookings(current_user):
    bookings = Booking.query.order_by(Booking.created_at.desc()).all()

    return jsonify([{
        'id': b.id,
        'user_id': b.user_id,
        'user_name': b.user.full_name,
        'trek_id': b.trek_id,
        'trek_name': b.trek.name,
        'status': b.status,
        'payment_status': b.payment_status,
        'amount_paid': b.amount_paid,
        'booking_date': b.booking_date.isoformat(),
    } for b in bookings])


# ---------- Manual job triggers (Milestone 7) ----------
#
# The real jobs run on a schedule (see app.py's beat schedule: daily
# reminders at 8 AM, monthly report on the 1st) — these endpoints let
# Admin trigger them on demand instead, since waiting for the actual
# schedule isn't practical for testing or a live demo.

@admin_bp.route('/jobs/trigger-daily-reminders', methods=['POST'])
@token_required
@role_required('admin')
def trigger_daily_reminders(current_user):
    import tasks
    task = tasks.daily_trek_reminders.delay()
    return jsonify({'message': 'Daily reminder job queued', 'task_id': task.id})


@admin_bp.route('/jobs/trigger-monthly-report', methods=['POST'])
@token_required
@role_required('admin')
def trigger_monthly_report(current_user):
    import tasks
    # Optional ?year=2026&month=7 to report on a specific month
    # (useful for testing/demo) instead of last month (the default
    # used by the real scheduled run).
    year = request.args.get('year', type=int)
    month = request.args.get('month', type=int)
    task = tasks.monthly_admin_report.delay(year=year, month=month)
    return jsonify({'message': 'Monthly report job queued', 'task_id': task.id})