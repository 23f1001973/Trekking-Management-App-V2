import os
import csv
from datetime import date, datetime

from celery import shared_task
from flask import render_template

from models import User
from mail import send_email
from reports import get_upcoming_trek_bookings, get_monthly_report_data, get_user_booking_history_rows

EXPORTS_DIR = os.path.join(os.path.dirname(__file__), 'exports')


@shared_task(ignore_result=False, name='daily_trek_reminders')
def daily_trek_reminders():
    """
    Runs once a day (see the beat schedule in app.py). Emails every
    trekker who has a 'Booked' booking on a trek starting tomorrow —
    with a packing checklist and safety guidelines included, not just
    a bare "your trek is tomorrow" line.
    """
    bookings = get_upcoming_trek_bookings(days_ahead=1)

    sent = 0
    for booking in bookings:
        subject = f"Reminder: {booking.trek.name} starts tomorrow!"
        html = f"""
            <p>Hi {booking.user.full_name},</p>
            <p>This is a reminder that your trek <strong>{booking.trek.name}</strong>
            in {booking.trek.location} starts tomorrow ({booking.trek.start_date}).
            Difficulty: <strong>{booking.trek.difficulty}</strong>,
            Duration: <strong>{booking.trek.duration_days} day(s)</strong>.</p>

            <p><strong>What to pack:</strong></p>
            <ul>
                <li>Sturdy trekking shoes and comfortable socks</li>
                <li>Weather-appropriate clothing (layers recommended)</li>
                <li>Rain jacket / poncho</li>
                <li>Water bottle and energy snacks</li>
                <li>Basic first-aid kit and any personal medication</li>
                <li>Headlamp or torch with spare batteries</li>
                <li>Sunscreen, sunglasses, and a cap or hat</li>
                <li>Valid ID proof</li>
            </ul>

            <p><strong>Safety guidelines:</strong></p>
            <ul>
                <li>Always stay within sight of your group and trek staff</li>
                <li>Inform trek staff immediately if you feel unwell</li>
                <li>Stay hydrated and pace yourself, especially at altitude</li>
                <li>Do not stray from marked trails</li>
                <li>Carry emergency contact details with you at all times</li>
            </ul>

            <p>Pack your bags and get ready — see you on the trail!</p>
        """
        send_email(booking.user.email, subject, html)
        sent += 1

    return f"Sent {sent} reminder(s)"


@shared_task(ignore_result=False, name='monthly_admin_report')
def monthly_admin_report(year=None, month=None):
    """
    Runs on the 1st of every month via beat (see app.py), reporting on
    the month that just ended — that call passes no arguments, so the
    defaults below kick in. year/month can be passed explicitly (e.g.
    from the admin's manual "trigger now" button) to generate a report
    for a specific month instead, which is useful for testing/demo
    since waiting for month-end isn't practical.
    """
    if year is None or month is None:
        today = date.today()
        if today.month == 1:
            year, month = today.year - 1, 12
        else:
            year, month = today.year, today.month - 1

    data = get_monthly_report_data(year, month)
    html = render_template('monthly_report.html', data=data)

    admins = User.query.filter_by(role='admin').all()
    for admin in admins:
        send_email(admin.email, f"Monthly Trekking Report — {month}/{year}", html)

    return f"Monthly report sent to {len(admins)} admin(s)"


@shared_task(ignore_result=False, name='export_user_csv')
def export_user_csv(user_id):
    """
    User-triggered, asynchronous CSV export of their own booking
    history. Writes to a private exports/ folder (NOT static/) since
    static/ is publicly servable over HTTP — a booking history file
    has no business being guessable/downloadable by anyone else.
    The download route in user_routes.py checks filename ownership
    before serving it.
    """
    os.makedirs(EXPORTS_DIR, exist_ok=True)

    rows = get_user_booking_history_rows(user_id)
    timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
    filename = f"trekking_history_user{user_id}_{timestamp}.csv"
    filepath = os.path.join(EXPORTS_DIR, filename)

    with open(filepath, 'w', newline='') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=[
            'trek_name', 'location', 'start_date', 'end_date',
            'status', 'payment_status', 'amount_paid', 'booking_date'
        ])
        writer.writeheader()
        writer.writerows(rows)

    return filename