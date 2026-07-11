from datetime import datetime

from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash

from database import db
from cache import cache
from models import User, Trek, Booking
from decorators import token_required, role_required

user_bp = Blueprint('user', __name__, url_prefix='/api/user')


# ---------- Profile ----------

@user_bp.route('/profile', methods=['GET'])
@token_required
@role_required('user')
def get_profile(current_user):
    return jsonify({
        'id': current_user.id,
        'username': current_user.username,
        'email': current_user.email,
        'full_name': current_user.full_name,
        'phone': current_user.phone,
    })


@user_bp.route('/profile', methods=['PUT'])
@token_required
@role_required('user')
def update_profile(current_user):
    data = request.get_json(silent=True) or {}

    if 'full_name' in data and data['full_name']:
        current_user.full_name = data['full_name']
    if 'phone' in data:
        current_user.phone = data['phone']
    # Password change is optional — only touched if a non-empty value
    # is actually sent, so a profile-details-only update can't
    # accidentally wipe the password.
    if data.get('password'):
        current_user.password_hash = generate_password_hash(data['password'])

    db.session.commit()
    return jsonify({'message': 'Profile updated'})


# ---------- Browse / search treks ----------

@user_bp.route('/treks', methods=['GET'])
@token_required
@role_required('user')
def browse_treks(current_user):
    """
    Only treks with status='Open' are bookable, so that's the only
    thing trekkers can browse here — a 'Pending'/'Closed' trek simply
    doesn't show up, rather than showing up with a disabled button.
    """
    query = Trek.query.filter_by(status='Open')

    search = request.args.get('q')
    if search:
        query = query.filter(
            db.or_(Trek.name.ilike(f'%{search}%'), Trek.location.ilike(f'%{search}%'))
        )

    difficulty = request.args.get('difficulty')
    if difficulty:
        query = query.filter(Trek.difficulty == difficulty)

    location = request.args.get('location')
    if location:
        query = query.filter(Trek.location.ilike(f'%{location}%'))

    max_duration = request.args.get('max_duration')
    if max_duration:
        try:
            query = query.filter(Trek.duration_days <= int(max_duration))
        except ValueError:
            pass

    treks = query.order_by(Trek.start_date.asc()).all()

    return jsonify([{
        'id': t.id,
        'name': t.name,
        'location': t.location,
        'difficulty': t.difficulty,
        'duration_days': t.duration_days,
        'available_slots': t.available_slots,
        'start_date': t.start_date.isoformat(),
        'end_date': t.end_date.isoformat(),
        'price': t.price,
        'description': t.description,
    } for t in treks])


# ---------- Booking ----------

@user_bp.route('/bookings', methods=['POST'])
@token_required
@role_required('user')
def create_booking(current_user):
    data = request.get_json(silent=True) or {}
    trek_id = data.get('trek_id')

    trek = Trek.query.get(trek_id)
    if not trek:
        return jsonify({'message': 'Trek not found'}), 404

    if trek.status != 'Open':
        return jsonify({'message': 'This trek is not open for booking'}), 400

    if trek.available_slots <= 0:
        return jsonify({'message': 'No slots available for this trek'}), 400

    existing = Booking.query.filter_by(
        user_id=current_user.id, trek_id=trek.id, status='Booked'
    ).first()
    if existing:
        return jsonify({'message': 'You have already booked this trek'}), 409

    booking = Booking(user_id=current_user.id, trek_id=trek.id, status='Booked')
    trek.available_slots -= 1
    db.session.add(booking)
    db.session.commit()

    # A new booking changes total_bookings/total_revenue on the admin
    # dashboard — rather than waiting up to 30s for that cache to
    # expire on its own, clear it immediately so Admin sees the
    # update right away. This is the "refresh policy" half of
    # Milestone 8 (expiry handles the general case, this handles the
    # one moment where staleness would be most noticeable).
    cache.clear()

    return jsonify({'message': f'Successfully booked {trek.name}', 'booking_id': booking.id}), 201


@user_bp.route('/bookings', methods=['GET'])
@token_required
@role_required('user')
def my_bookings(current_user):
    bookings = Booking.query.filter_by(user_id=current_user.id).order_by(Booking.created_at.desc()).all()

    return jsonify([{
        'id': b.id,
        'trek_id': b.trek_id,
        'trek_name': b.trek.name,
        'location': b.trek.location,
        'trek_status': b.trek.status,
        'start_date': b.trek.start_date.isoformat(),
        'end_date': b.trek.end_date.isoformat(),
        'status': b.status,
        'payment_status': b.payment_status,
        'amount_paid': b.amount_paid,
        'price': b.trek.price,
        'booking_date': b.booking_date.isoformat(),
    } for b in bookings])


@user_bp.route('/bookings/<int:booking_id>/cancel', methods=['PUT'])
@token_required
@role_required('user')
def cancel_booking(current_user, booking_id):
    booking = Booking.query.filter_by(id=booking_id, user_id=current_user.id).first()
    if not booking:
        return jsonify({'message': 'Booking not found'}), 404
    if booking.status != 'Booked':
        return jsonify({'message': f'Cannot cancel a booking that is already {booking.status}'}), 400

    booking.status = 'Cancelled'
    booking.trek.available_slots += 1  # give the slot back
    db.session.commit()
    return jsonify({'message': 'Booking cancelled'})


@user_bp.route('/bookings/<int:booking_id>/pay', methods=['PUT'])
@token_required
@role_required('user')
def pay_booking(current_user, booking_id):
    """
    Dummy payment simulation — no real gateway. Just flips the
    booking's payment fields, matching the pattern from the reference
    projects (modal collects fake card details client-side, this
    endpoint just marks it paid).
    """
    booking = Booking.query.filter_by(id=booking_id, user_id=current_user.id).first()
    if not booking:
        return jsonify({'message': 'Booking not found'}), 404
    if booking.payment_status == 'Paid':
        return jsonify({'message': 'This booking is already paid'}), 400
    if booking.status != 'Booked':
        return jsonify({'message': f'Cannot pay for a booking that is {booking.status}'}), 400

    booking.payment_status = 'Paid'
    booking.amount_paid = booking.trek.price
    booking.payment_date = datetime.utcnow()
    db.session.commit()

    return jsonify({'message': 'Payment Successful', 'amount_paid': booking.amount_paid})


# ---------- CSV export (Milestone 7) ----------
#
# Runs asynchronously via Celery rather than generating the file
# inline in the request — for a large booking history this avoids
# tying up the web server, and matches the spec's "trigger batch jobs
# asynchronously and notify users once export is complete." The
# frontend polls the status endpoint until it's ready, then shows a
# download link (see UserDashboard.js).

@user_bp.route('/export-csv', methods=['POST'])
@token_required
@role_required('user')
def trigger_csv_export(current_user):
    import tasks
    task = tasks.export_user_csv.delay(current_user.id)
    return jsonify({'message': 'Export started', 'task_id': task.id})


@user_bp.route('/export-csv/status/<task_id>', methods=['GET'])
@token_required
@role_required('user')
def csv_export_status(current_user, task_id):
    from celery.result import AsyncResult
    result = AsyncResult(task_id)

    if not result.ready():
        return jsonify({'status': 'PENDING'})

    filename = result.get()
    return jsonify({'status': 'SUCCESS', 'filename': filename})


@user_bp.route('/export-csv/download/<filename>', methods=['GET'])
@token_required
@role_required('user')
def download_csv_export(current_user, filename):
    import os
    from flask import send_from_directory

    # Filenames are 'trekking_history_user{id}_{timestamp}.csv' — this
    # check is what stops trekker A from downloading trekker B's
    # export just by guessing/incrementing a filename.
    expected_prefix = f'trekking_history_user{current_user.id}_'
    if not filename.startswith(expected_prefix):
        return jsonify({'message': 'Not found'}), 404

    exports_dir = os.path.join(os.path.dirname(__file__), 'exports')
    return send_from_directory(exports_dir, filename, as_attachment=True)