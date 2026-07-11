from flask import Blueprint, request, jsonify

from database import db
from models import User, Trek, Booking, TREK_STATUSES, complete_bookings_for_trek
from decorators import token_required, role_required

staff_bp = Blueprint('staff', __name__, url_prefix='/api/staff')

# Staff can move a trek forward through Open -> Closed -> Ongoing ->
# Completed, but cannot set it back to Pending — that would effectively
# un-publish it, and cannot touch it while it's still Pending in the
# first place (see the check in update_my_trek below), since Admin
# hasn't published it yet.
ALLOWED_STAFF_STATUSES = [s for s in TREK_STATUSES if s != 'Pending']


def _get_own_trek_or_none(trek_id, current_user):
    """
    Fetches a trek only if it's actually assigned to current_user.
    Returns None if the trek doesn't exist OR belongs to someone else —
    callers can't tell which from the return value alone, which is
    intentional: we don't want to leak "this trek exists but isn't
    yours" vs "this trek doesn't exist" to a staff member probing IDs.
    """
    return Trek.query.filter_by(id=trek_id, assigned_staff_id=current_user.id).first()


@staff_bp.route('/dashboard', methods=['GET'])
@token_required
@role_required('staff')
def dashboard(current_user):
    assigned_treks = Trek.query.filter_by(assigned_staff_id=current_user.id).all()
    trek_ids = [t.id for t in assigned_treks]

    registered_trekkers_count = 0
    if trek_ids:
        registered_trekkers_count = Booking.query.filter(
            Booking.trek_id.in_(trek_ids),
            Booking.status == 'Booked'
        ).count()

    return jsonify({
        'assigned_trek_count': len(assigned_treks),
        'registered_trekkers_count': registered_trekkers_count,
        'treks_by_status': {
            status: len([t for t in assigned_treks if t.status == status])
            for status in set(t.status for t in assigned_treks)
        },
    })


@staff_bp.route('/treks', methods=['GET'])
@token_required
@role_required('staff')
def list_my_treks(current_user):
    """
    Only treks assigned to this staff member — enforced by the query
    itself (filter_by assigned_staff_id=current_user.id), not just by
    role_required('staff'). This is the actual mechanism behind
    "Access only assigned treks."
    """
    treks = Trek.query.filter_by(assigned_staff_id=current_user.id).all()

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
        'registered_count': Booking.query.filter_by(trek_id=t.id, status='Booked').count(),
    } for t in treks])


@staff_bp.route('/treks/<int:trek_id>', methods=['PUT'])
@token_required
@role_required('staff')
def update_my_trek(current_user, trek_id):
    """
    Updates available_slots and/or status. Covers both "Update
    available trek slots" and "Update trek status (Open/Closed)" /
    "Mark treks as started/ongoing/completed" from the spec — they're
    really the same action (edit some fields on your trek), so one
    endpoint handles both rather than splitting into two nearly
    identical routes.
    """
    trek = _get_own_trek_or_none(trek_id, current_user)
    if not trek:
        return jsonify({'message': 'Trek not found or not assigned to you'}), 403

    if trek.status == 'Pending':
        return jsonify({
            'message': 'This trek is still Pending admin approval and has not been published (Open) yet. Ask Admin to publish it before managing it.'
        }), 400

    data = request.get_json(silent=True) or {}

    if 'available_slots' in data:
        try:
            new_slots = int(data['available_slots'])
        except (ValueError, TypeError):
            return jsonify({'message': 'available_slots must be a number'}), 400
        if new_slots < 0:
            return jsonify({'message': 'available_slots cannot be negative'}), 400
        trek.available_slots = new_slots

    if 'status' in data:
        if data['status'] not in ALLOWED_STAFF_STATUSES:
            return jsonify({
                'message': f'status must be one of {ALLOWED_STAFF_STATUSES}'
            }), 400
        trek.status = data['status']
        if trek.status == 'Completed':
            complete_bookings_for_trek(trek)

    db.session.commit()
    return jsonify({'message': 'Trek updated', 'status': trek.status, 'available_slots': trek.available_slots})


@staff_bp.route('/treks/<int:trek_id>/participants', methods=['GET'])
@token_required
@role_required('staff')
def trek_participants(current_user, trek_id):
    trek = _get_own_trek_or_none(trek_id, current_user)
    if not trek:
        return jsonify({'message': 'Trek not found or not assigned to you'}), 403

    bookings = Booking.query.filter_by(trek_id=trek.id).all()

    return jsonify([{
        'booking_id': b.id,
        'user_id': b.user_id,
        'full_name': b.user.full_name,
        'email': b.user.email,
        'phone': b.user.phone,
        'status': b.status,
        'payment_status': b.payment_status,
        'booking_date': b.booking_date.isoformat(),
    } for b in bookings])