from flask import Blueprint, request, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from models import db, User
from werkzeug.security import check_password_hash

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/api/register', methods=['POST'])
def register():
    """User registration endpoint"""
    data = request.get_json()
    
    if not data or not data.get('username') or not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Missing required fields'}), 400
    
    # Check if user already exists
    if User.query.filter_by(username=data['username']).first():
        return jsonify({'error': 'Username already exists'}), 400
    
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'error': 'Email already exists'}), 400
    
    # Create new user
    user = User(
        username=data['username'],
        email=data['email']
    )
    user.set_password(data['password'])
    
    try:
        db.session.add(user)
        db.session.commit()
        login_user(user)
        return jsonify({
            'message': 'User registered successfully',
            'user': user.to_dict()
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/api/login', methods=['POST'])
def login():
    """User login endpoint - uses email as per specification"""
    data = request.get_json()
    
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Email and password required'}), 400
    
    user = User.query.filter_by(email=data['email']).first()
    
    if user and user.is_active and user.check_password(data['password']):
        login_user(user, remember=data.get('remember', False))
        return jsonify({
            'message': 'Login successful',
            'user': user.to_dict()
        }), 200
    else:
        return jsonify({'error': 'Invalid email or password'}), 401

@auth_bp.route('/api/logout', methods=['POST'])
@login_required
def logout():
    """User logout endpoint"""
    logout_user()
    return jsonify({'message': 'Logout successful'}), 200

@auth_bp.route('/api/current_user', methods=['GET'])
@login_required
def get_current_user():
    """Get current authenticated user"""
    return jsonify({'user': current_user.to_dict()}), 200

@auth_bp.route('/api/profile', methods=['GET'])
@login_required
def get_profile():
    """Get user profile"""
    return jsonify({'user': current_user.to_dict()}), 200

@auth_bp.route('/api/profile', methods=['PUT'])
@login_required
def update_profile():
    """Update user profile - name, avatar, timezone"""
    data = request.get_json()
    
    if data.get('name') is not None:
        current_user.name = data['name']
    if data.get('avatar') is not None:
        current_user.avatar = data['avatar']
    if data.get('timezone') is not None:
        current_user.timezone = data['timezone']
    
    try:
        db.session.commit()
        return jsonify({'user': current_user.to_dict()}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

