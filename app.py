import os
from flask import Flask

from database import db
from models import initialize_db
from models import User, StaffProfile, Trek, Booking 


def create_app():
    app = Flask(__name__)

    # instance_path is Flask's built-in convention for files that should
    # NOT be publicly servable (unlike static/, which Flask serves directly
    # over HTTP). Since app.py lives at the project root, Flask resolves
    # instance_path to <project_root>/instance automatically.
    os.makedirs(app.instance_path, exist_ok=True)

    db_path = os.path.join(app.instance_path, 'tms.db')
    app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{db_path}"
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)
    initialize_db(app)  # creates tables (if missing) + seeds admin (if missing)

    return app


app = create_app()


@app.route('/')
def index():
    return {"message": "Trekking Management App backend is running."}


if __name__ == '__main__':
    app.run(debug=True)