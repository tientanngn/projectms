from flask_socketio import SocketIO, emit, join_room, leave_room, disconnect
from flask_login import current_user
from functools import wraps

# Let Flask-SocketIO auto-detect the best async mode
# Options: 'threading', 'eventlet', 'gevent', or None (auto-detect)
socketio = SocketIO(cors_allowed_origins="*")

def authenticated_only(f):
    """Decorator to ensure user is authenticated for SocketIO events"""
    @wraps(f)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            disconnect()
        else:
            return f(*args, **kwargs)
    return wrapped

@socketio.on('connect')
@authenticated_only
def handle_connect():
    """Handle client connection"""
    user_room = f'user_{current_user.id}'
    join_room(user_room)
    emit('connected', {'message': f'Connected as {current_user.username}', 'user_id': current_user.id})
    print(f"User {current_user.username} (ID: {current_user.id}) connected to room {user_room}")

@socketio.on('disconnect')
@authenticated_only
def handle_disconnect():
    """Handle client disconnection"""
    user_room = f'user_{current_user.id}'
    leave_room(user_room)
    print(f"User {current_user.username} (ID: {current_user.id}) disconnected")

@socketio.on('join_project')
@authenticated_only
def handle_join_project(data):
    """Join a project room for real-time updates - with security check"""
    from models import Project
    
    project_id = data.get('project_id')
    if not project_id:
        emit('error', {'message': 'project_id required'})
        return
    
    # Security check: only project members can join project room
    project = Project.query.get(project_id)
    if not project:
        emit('error', {'message': 'Project not found'})
        return
    
    if not project.is_member(current_user.id):
        emit('error', {'message': 'Unauthorized - not a project member'})
        return
    
    room = f'project_{project_id}'
    join_room(room)
    emit('joined_project', {'project_id': project_id, 'room': room})
    print(f"User {current_user.username} (ID: {current_user.id}) joined project room {room}")

@socketio.on('leave_project')
@authenticated_only
def handle_leave_project(data):
    """Leave a project room"""
    project_id = data.get('project_id')
    if project_id:
        room = f'project_{project_id}'
        leave_room(room)
        emit('left_project', {'project_id': project_id})

def emit_task_update(user_id, data):
    """Emit task update to a specific user"""
    user_room = f'user_{user_id}'
    print(f"[DEBUG] Emitting task_update to room {user_room}")
    socketio.emit('task_update', data, room=user_room, namespace='/')

def emit_project_update(project_id, data):
    """Emit project update to all users in project room"""
    project_room = f'project_{project_id}'
    print(f"[DEBUG] Emitting project_update to room {project_room}, type: {data.get('type', 'unknown')}")
    socketio.emit('project_update', data, room=project_room, namespace='/')

def emit_notification(user_id, notification_data):
    """Emit notification to a specific user"""
    user_room = f'user_{user_id}'
    print(f"[DEBUG] Emitting notification to room {user_room}: {notification_data.get('message', 'No message')}")
    try:
        socketio.emit('notification', notification_data, room=user_room, namespace='/')
        print(f"[DEBUG] Notification emitted successfully to {user_room}")
    except Exception as e:
        print(f"[ERROR] Failed to emit notification to {user_room}: {e}")

