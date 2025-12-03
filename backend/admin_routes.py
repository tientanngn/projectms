from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from models import db, User, UserRole
from werkzeug.security import generate_password_hash

admin_bp = Blueprint('admin', __name__)

def admin_required(f):
    """Decorator to ensure user is admin"""
    from functools import wraps
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if current_user.role != UserRole.ADMIN:
            return jsonify({'error': 'Admin access required'}), 403
        return f(*args, **kwargs)
    return decorated_function

@admin_bp.route('/api/admin/users', methods=['GET'])
@admin_required
def get_all_users():
    """Get all users - admin only"""
    try:
        users = User.query.all()
        return jsonify({'users': [u.to_dict() for u in users]}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/api/admin/users', methods=['POST'])
@admin_required
def create_user():
    """Create a new user - admin only"""
    data = request.get_json()
    
    if not data or not data.get('username') or not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Missing required fields: username, email, password'}), 400
    
    # Check if user already exists
    if User.query.filter_by(username=data['username']).first():
        return jsonify({'error': 'Username already exists'}), 400
    
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'error': 'Email already exists'}), 400
    
    # Parse role (default: MEMBER)
    role = UserRole.MEMBER
    if data.get('role'):
        try:
            role = UserRole(data['role'])
        except ValueError:
            pass
    
    # Create new user
    user = User(
        username=data['username'],
        email=data['email'],
        name=data.get('name'),
        avatar=data.get('avatar'),
        timezone=data.get('timezone', 'UTC'),
        role=role
    )
    user.set_password(data['password'])
    
    try:
        db.session.add(user)
        db.session.commit()
        return jsonify({
            'message': 'User created successfully',
            'user': user.to_dict()
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/api/admin/users/<int:user_id>', methods=['GET'])
@admin_required
def get_user(user_id):
    """Get a specific user - admin only"""
    user = User.query.get_or_404(user_id)
    return jsonify({'user': user.to_dict()}), 200

@admin_bp.route('/api/admin/users/<int:user_id>', methods=['PUT'])
@admin_required
def update_user(user_id):
    """Update a user - admin only"""
    user = User.query.get_or_404(user_id)
    data = request.get_json()
    
    # Don't allow admin to change their own role
    if user_id == current_user.id and data.get('role'):
        return jsonify({'error': 'Cannot change your own role'}), 400
    
    if data.get('username') and data['username'] != user.username:
        # Check if new username is taken
        if User.query.filter_by(username=data['username']).first():
            return jsonify({'error': 'Username already exists'}), 400
        user.username = data['username']
    
    if data.get('email') and data['email'] != user.email:
        # Check if new email is taken
        if User.query.filter_by(email=data['email']).first():
            return jsonify({'error': 'Email already exists'}), 400
        user.email = data['email']
    
    if data.get('name') is not None:
        user.name = data['name']
    if data.get('avatar') is not None:
        user.avatar = data['avatar']
    if data.get('timezone') is not None:
        user.timezone = data['timezone']
    if data.get('role'):
        try:
            user.role = UserRole(data['role'])
        except ValueError:
            pass
    if data.get('is_active') is not None:
        user.is_active = data['is_active']
    if data.get('password'):
        user.set_password(data['password'])
    
    try:
        db.session.commit()
        return jsonify({'user': user.to_dict()}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/api/admin/users/<int:user_id>', methods=['DELETE'])
@admin_required
def delete_user(user_id):
    """Delete a user - admin only"""
    user = User.query.get_or_404(user_id)
    
    # Don't allow admin to delete themselves
    if user_id == current_user.id:
        return jsonify({'error': 'Cannot delete your own account'}), 400
    
    try:
        db.session.delete(user)
        db.session.commit()
        return jsonify({'message': 'User deleted successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

