import os
from flask import Flask

from config import Config
from database import db
from cache import cache
from models import initialize_db
from auth_routes import auth_bp
from admin_routes import admin_bp
from staff_routes import staff_bp
from user_routes import user_bp
from celery_init import celery_init_app

# Import model classes so they register with SQLAlchemy's metadata.
# Without this import, db.create_all() would see zero tables, since
# nothing would have triggered models.py to actually run.
from models import User, StaffProfile, Trek, Booking  # noqa: F401


def create_app():
    app = Flask(__name__, static_folder='frontend/static', static_url_path='/static')
    app.config.from_object(Config)

    # instance_path is Flask's built-in convention for files that should
    # NOT be publicly servable (unlike static/, which Flask serves directly
    # over HTTP). Since app.py lives at the project root, Flask resolves
    # instance_path to <project_root>/instance automatically.
    os.makedirs(app.instance_path, exist_ok=True)

    db_path = os.path.join(app.instance_path, 'tms.db')
    app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{db_path}"
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)
    cache.init_app(app)
    initialize_db(app)  # creates tables (if missing) + seeds admin (if missing)

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(staff_bp)
    app.register_blueprint(user_bp)

    return app


app = create_app()

celery = celery_init_app(app)

# Importing tasks.py here (after celery_init_app) is what registers
# daily_trek_reminders / monthly_admin_report / export_user_csv with
# this celery instance — without this import, Celery Beat and workers
# would have no idea these tasks exist.
import tasks  # noqa: E402,F401

from celery.schedules import crontab


@celery.on_after_finalize.connect
def setup_periodic_tasks(sender, **kwargs):
    # Every day at 8:00 AM — remind trekkers about treks starting tomorrow.
    sender.add_periodic_task(
        crontab(hour=8, minute=0),
        tasks.daily_trek_reminders.s(),
        name='daily trek reminders'
    )
    # 1st of every month at 6:00 AM — email admin last month's report.
    sender.add_periodic_task(
        crontab(day_of_month=1, hour=6, minute=0),
        tasks.monthly_admin_report.s(),
        name='monthly admin report'
    )


@app.route('/')
def index():
    return app.send_static_file('index.html')


@app.route('/<path:path>')
def catch_all(path):
    # Vue Router uses "history mode" (clean URLs like /admin instead of
    # /#/admin), which means the browser can request /admin directly
    # (e.g. on a page refresh). Flask has no route for that path, so
    # without this catch-all it would 404 — instead we hand back
    # index.html again and let Vue Router figure out what to render
    # client-side. API routes are excluded so a typo'd API URL still
    # correctly 404s instead of returning HTML.
    if path.startswith('api/'):
        return {'message': 'Not found'}, 404
    return app.send_static_file('index.html')


if __name__ == '__main__':
    app.run(debug=True)