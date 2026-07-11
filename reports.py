from datetime import date, timedelta
import calendar

from models import Trek, Booking, User


def get_upcoming_trek_bookings(reference_date=None, days_ahead=1):
    """
    Finds all active ('Booked') bookings for treks starting exactly
    `days_ahead` days from reference_date (defaults to today). Used by
    the daily reminder job — "remind trekkers about treks starting
    tomorrow" is days_ahead=1.

    Only treks that are actually going to happen are included
    (Open/Closed/Ongoing) — a Pending trek was never published, and a
    Cancelled/Completed one doesn't need a "coming up" reminder.
    """
    if reference_date is None:
        reference_date = date.today()
    target_date = reference_date + timedelta(days=days_ahead)

    return (
        Booking.query
        .join(Trek)
        .filter(
            Trek.start_date == target_date,
            Trek.status.in_(['Open', 'Closed', 'Ongoing']),
            Booking.status == 'Booked'
        )
        .all()
    )


def get_monthly_report_data(year, month):
    """
    Stats for the admin's monthly report:
      - treks_conducted: treks that reached 'Completed' with an
        end_date inside the given month
      - total_participants: distinct trekkers with a 'Completed'
        booking on one of those treks
      - popular_treks: the completed treks with the most bookings,
        most-booked first
    """
    days_in_month = calendar.monthrange(year, month)[1]
    month_start = date(year, month, 1)
    month_end = date(year, month, days_in_month)

    completed_treks = Trek.query.filter(
        Trek.status == 'Completed',
        Trek.end_date >= month_start,
        Trek.end_date <= month_end,
    ).all()

    trek_ids = [t.id for t in completed_treks]

    participant_ids = set()
    popular = []
    for trek in completed_treks:
        completed_bookings = [b for b in trek.bookings if b.status == 'Completed']
        for b in completed_bookings:
            participant_ids.add(b.user_id)
        popular.append({'name': trek.name, 'location': trek.location, 'participant_count': len(completed_bookings)})

    popular.sort(key=lambda x: x['participant_count'], reverse=True)

    return {
        'year': year,
        'month': month,
        'treks_conducted': len(completed_treks),
        'total_participants': len(participant_ids),
        'popular_treks': popular,
    }


def get_user_booking_history_rows(user_id):
    """
    Row data for the CSV export — one row per booking, oldest first.
    Kept as plain dicts (not raw SQLAlchemy objects) so the CSV-writing
    code in tasks.py doesn't need to know anything about the DB layer.
    """
    bookings = (
        Booking.query
        .filter_by(user_id=user_id)
        .order_by(Booking.booking_date.asc())
        .all()
    )
    return [{
        'trek_name': b.trek.name,
        'location': b.trek.location,
        'start_date': b.trek.start_date.isoformat(),
        'end_date': b.trek.end_date.isoformat(),
        'status': b.status,
        'payment_status': b.payment_status,
        'amount_paid': b.amount_paid,
        'booking_date': b.booking_date.strftime('%Y-%m-%d %H:%M'),
    } for b in bookings]