from datetime import datetime, timezone

from flask import Blueprint, request, jsonify, current_app
from werkzeug.security import generate_password_hash, check_password_hash
import jwt

from database import db
from models import User

auth_bp = Blueprint('auth', __name__, url_prefix='/api')


@auth_bp.route('/register', methods=['POST'])
def register():
    """
    Self-registration for Trekkers only.

    Note: role is intentionally hardcoded to 'user' below and never
    read from the request body. This is the actual enforcement of
    "Trek Staff: login only (created by Admin)" and "Admin: predefined
    login only" — there simply is no code path here that can produce
    a staff or admin account.
    """
    data = request.get_json(silent=True) or {}

    required_fields = ['username', 'email', 'password', 'full_name']
    missing = [field for field in required_fields if not data.get(field)]
    if missing:
        return jsonify({'message': f'Missing required field(s): {", ".join(missing)}'}), 400

    if User.query.filter_by(email=data['email']).first():
        return jsonify({'message': 'Email already registered'}), 409

    user = User(
        username=data['username'],
        email=data['email'],
        password_hash=generate_password_hash(data['password']),
        role='user',
        full_name=data['full_name'],
        phone=data.get('phone'),
    )
    db.session.add(user)
    db.session.commit()

    return jsonify({'message': 'Registered successfully. Please log in.'}), 201


@auth_bp.route('/login', methods=['POST'])
def login():
    """
    Login for all three roles (admin, staff, user). Same endpoint for
    everyone — the response's `role` field is what the Vue frontend
    uses to redirect to the correct dashboard.
    """
    data = request.get_json(silent=True) or {}
    email = data.get('email')
    password = data.get('password')

    if not email or not password:
        return jsonify({'message': 'Email and password are required'}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({'message': 'Invalid email or password'}), 401

    if not user.is_active:
        return jsonify({'message': 'Account is deactivated. Contact admin.'}), 403

    payload = {
        'user_id': user.id,
        'role': user.role,
        'exp': datetime.now(timezone.utc) + current_app.config['JWT_EXPIRATION'],
    }
    token = jwt.encode(payload, current_app.config['SECRET_KEY'], algorithm='HS256')

    return jsonify({
        'token': token,
        'role': user.role,
        'user_id': user.id,
        'username': user.username,
        'full_name': user.full_name,
    }), 200