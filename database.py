from flask_sqlalchemy import SQLAlchemy

# Single shared SQLAlchemy instance.
# Kept in its own file (not inside app.py or models.py) so that both
# app.py and models.py can import `db` without causing a circular import.
db = SQLAlchemy()