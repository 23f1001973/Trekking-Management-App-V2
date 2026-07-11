from functools import wraps
from flask import request, jsonify, current_app
import jwt

from models import User


def token_required(f):
    """
    Reads 'Authorization: Bearer <token>' header, verifies the JWT,
    loads the corresponding User, and passes it as the first argument
    to the wrapped view function.

    Usage:
        @app.route('/api/something')
        @token_required
        def something(current_user):
            ...
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({'message': 'Token is missing or malformed'}), 401

        token = auth_header.split(' ', 1)[1]
        try:
            payload = jwt.decode(token, current_app.config['SECRET_KEY'], algorithms=['HS256'])
        except jwt.ExpiredSignatureError:
            return jsonify({'message': 'Token has expired, please log in again'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'message': 'Invalid token'}), 401

        current_user = User.query.get(payload.get('user_id'))
        if not current_user or not current_user.is_active:
            return jsonify({'message': 'User not found or account deactivated'}), 401

        return f(current_user, *args, **kwargs)
    return decorated


def role_required(*allowed_roles):
    """
    Stacks under @token_required (token_required on top, role_required
    directly above the view function):

        @app.route('/api/admin/something')
        @token_required
        @role_required('admin')
        def something(current_user):
            ...
    """
    def decorator(f):
        @wraps(f)
        def decorated(current_user, *args, **kwargs):
            if current_user.role not in allowed_roles:
                return jsonify({'message': 'Forbidden: insufficient permissions'}), 403
            return f(current_user, *args, **kwargs)
        return decorated
    return decorator