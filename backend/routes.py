from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from models import db, Task, Project, Notification, TaskStatus, Priority, ProjectMember, TaskAssignee, ActivityLog, User, UserRole, ProjectVisibility, ProjectMemberRole
from datetime import datetime
import json

tasks_bp = Blueprint('tasks', __name__)
projects_bp = Blueprint('projects', __name__)
notifications_bp = Blueprint('notifications', __name__)
activity_bp = Blueprint('activity', __name__)

# Helper function to log activities
def log_activity(user_id, action, task_id=None, project_id=None, metadata=None):
    """Log an activity for audit trail"""
    activity = ActivityLog(
        user_id=user_id,
        task_id=task_id,
        project_id=project_id,
        action=action,
        activity_metadata=json.dumps(metadata) if metadata else None
    )
    db.session.add(activity)
    return activity

# Helper function to notify all project members
def notify_project_members(project_id, message, notification_type='project_update', task_id=None, exclude_user_id=None):
    """Send notification to all project members"""
    project = Project.query.get(project_id)
    if not project:
        return
    
    # Get all member IDs (including creator)
    member_ids = [project.created_by]
    members = ProjectMember.query.filter_by(project_id=project_id).all()
    member_ids.extend([m.user_id for m in members])
    
    # Remove duplicates and exclude user if specified
    member_ids = list(set(member_ids))
    if exclude_user_id:
        member_ids = [uid for uid in member_ids if uid != exclude_user_id]
    
    # Create notifications
    from socketio_handlers import emit_notification
    for user_id in member_ids:
        notification = Notification(
            user_id=user_id,
            task_id=task_id,
            message=message,
            type=notification_type
        )
        db.session.add(notification)
        emit_notification(user_id, notification.to_dict())
    
    db.session.commit()

# ==================== PROJECT ROUTES ====================

@projects_bp.route('/api/projects', methods=['GET'])
@login_required
def get_projects():
    """Get all projects for current user (created by, member of, or public)"""
    try:
        # Get projects created by user
        created_projects = Project.query.filter_by(created_by=current_user.id).all()
        
        # Get projects where user is a member
        member_projects = Project.query.join(ProjectMember).filter(
            ProjectMember.user_id == current_user.id
        ).all()
        
        # Get public projects (user can view even if not a member)
        public_projects = Project.query.filter_by(visibility=ProjectVisibility.PUBLIC).all()
        
        # Combine and deduplicate (use dict to preserve order and remove duplicates)
        all_projects_dict = {}
        for project in created_projects + member_projects + public_projects:
            all_projects_dict[project.id] = project
        
        all_projects = list(all_projects_dict.values())
        
        # Convert to dict and handle any errors
        projects_list = []
        for p in all_projects:
            try:
                projects_list.append(p.to_dict())
            except Exception as e:
                print(f"Error converting project {p.id} to dict: {e}")
                # Fallback: create basic dict
                projects_list.append({
                    'id': p.id,
                    'name': p.name or 'Unknown',
                    'description': p.description or '',
                    'created_by': p.created_by,
                    'visibility': getattr(p.visibility, 'value', 'private') if hasattr(p, 'visibility') else 'private',
                    'task_count': 0,
                    'member_count': 0,
                    'progress': {'total': 0, 'completed': 0, 'in_progress': 0, 'not_started': 0, 'completed_percent': 0, 'in_progress_percent': 0, 'not_started_percent': 0}
                })
        
        return jsonify({'projects': projects_list}), 200
    except Exception as e:
        print(f"Error in get_projects: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e), 'projects': []}), 500

@projects_bp.route('/api/projects', methods=['POST'])
@login_required
def create_project():
    """Create a new project"""
    data = request.get_json()
    
    if not data or not data.get('name'):
        return jsonify({'error': 'Project name is required'}), 400
    
    # Get visibility (default: PRIVATE)
    visibility_str = data.get('visibility', 'PRIVATE').upper()
    try:
        visibility = ProjectVisibility(visibility_str)
    except ValueError:
        visibility = ProjectVisibility.PRIVATE
    
    project = Project(
        name=data['name'],
        description=data.get('description', ''),
        created_by=current_user.id,
        visibility=visibility
    )
    
    try:
        db.session.add(project)
        db.session.flush()  # Get project.id
        log_activity(current_user.id, 'create_project', project_id=project.id,
                    metadata={'name': project.name})
        db.session.commit()
        return jsonify({'project': project.to_dict()}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@projects_bp.route('/api/projects/<int:project_id>', methods=['GET'])
@login_required
def get_project(project_id):
    """Get a specific project"""
    project = Project.query.get_or_404(project_id)
    if not project.can_view(current_user.id):
        return jsonify({'error': 'Unauthorized - cannot view this project'}), 403
    return jsonify({'project': project.to_dict()}), 200

@projects_bp.route('/api/projects/<int:project_id>/tasks', methods=['GET'])
@login_required
def get_project_tasks(project_id):
    """Get all tasks for a specific project - for Kanban board"""
    project = Project.query.get_or_404(project_id)
    if not project.is_member(current_user.id):
        return jsonify({'error': 'Unauthorized - not a project member'}), 403
    
    status = request.args.get('status')
    query = Task.query.filter_by(project_id=project_id)
    
    if status:
        try:
            status_enum = TaskStatus(status)
            query = query.filter_by(status=status_enum)
        except ValueError:
            pass
    
    tasks = query.order_by(Task.created_at.desc()).all()
    return jsonify({'tasks': [t.to_dict() for t in tasks]}), 200

@projects_bp.route('/api/projects/<int:project_id>/stats', methods=['GET'])
@login_required
def get_project_stats(project_id):
    """Get statistics for a specific project"""
    project = Project.query.get_or_404(project_id)
    if not project.is_member(current_user.id):
        return jsonify({'error': 'Unauthorized - not a project member'}), 403
    
    from datetime import datetime, timedelta
    now = datetime.utcnow()
    tomorrow = now + timedelta(hours=24)
    
    tasks = Task.query.filter_by(project_id=project_id).all()
    
    stats = {
        'total_tasks': len(tasks),
        'in_progress': len([t for t in tasks if t.status == TaskStatus.IN_PROGRESS]),
        'completed': len([t for t in tasks if t.status == TaskStatus.DONE]),
        'overdue': len([t for t in tasks if t.due_date and t.due_date < now and t.status != TaskStatus.DONE]),
        'due_soon': len([t for t in tasks if t.due_date and t.due_date >= now and t.due_date <= tomorrow and t.status != TaskStatus.DONE]),
        'my_tasks': len([t for t in tasks if t.assignee_id == current_user.id or current_user.id in t.get_assignee_ids()])
    }
    
    return jsonify({'stats': stats}), 200

@projects_bp.route('/api/projects/<int:project_id>', methods=['PUT'])
@login_required
def update_project(project_id):
    """Update a project - only creator or project manager can update"""
    project = Project.query.get_or_404(project_id)
    if not current_user.has_permission('manage_project', project):
        return jsonify({'error': 'Unauthorized'}), 403
    
    data = request.get_json()
    changes = []
    if data.get('name') and data['name'] != project.name:
        project.name = data['name']
        changes.append('name')
    if data.get('description') is not None and data['description'] != project.description:
        project.description = data['description']
        changes.append('description')
        if data.get('visibility'):
            try:
                visibility_str = data['visibility'].upper()
                new_visibility = ProjectVisibility(visibility_str)
                if new_visibility != project.visibility:
                    project.visibility = new_visibility
                    changes.append('visibility')
            except ValueError:
                pass
    
    try:
        log_activity(current_user.id, 'update_project', project_id=project_id, 
                    metadata={'changes': changes})
        
        # Notify all project members
        if changes:
            notify_project_members(
                project_id, 
                f"Project '{project.name}' has been updated by {current_user.username or current_user.email}",
                'project_updated',
                exclude_user_id=current_user.id
            )
        
        db.session.commit()
        
        # Emit real-time update
        from socketio_handlers import emit_project_update
        emit_project_update(project_id, {
            'type': 'project_updated',
            'project': project.to_dict()
        })
        
        return jsonify({'project': project.to_dict()}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@projects_bp.route('/api/projects/<int:project_id>', methods=['DELETE'])
@login_required
def delete_project(project_id):
    """Delete a project - only creator can delete"""
    project = Project.query.get_or_404(project_id)
    if project.created_by != current_user.id:
        return jsonify({'error': 'Unauthorized - only project creator can delete'}), 403
    
    try:
        db.session.delete(project)
        db.session.commit()
        return jsonify({'message': 'Project deleted successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@projects_bp.route('/api/projects/<int:project_id>/members', methods=['GET'])
@login_required
def get_project_members(project_id):
    """Get all members of a project"""
    project = Project.query.get_or_404(project_id)
    if not project.is_member(current_user.id):
        return jsonify({'error': 'Unauthorized - not a project member'}), 403
    
    members = ProjectMember.query.filter_by(project_id=project_id).all()
    creator = User.query.get(project.created_by)
    
    result = {
        'creator': creator.to_dict() if creator else None,
        'members': [m.to_dict() for m in members]
    }
    return jsonify(result), 200

@projects_bp.route('/api/projects/<int:project_id>/members', methods=['POST'])
@login_required
def invite_project_member(project_id):
    """Invite a member to a project"""
    project = Project.query.get_or_404(project_id)
    if not current_user.has_permission('manage_project', project):
        return jsonify({'error': 'Unauthorized - only project manager or creator can invite'}), 403
    
    data = request.get_json()
    user_id = data.get('user_id')
    email = data.get('email')
    
    if not user_id and not email:
        return jsonify({'error': 'user_id or email required'}), 400
    
    # Find user by ID or email
    if user_id:
        user = User.query.get(user_id)
    else:
        user = User.query.filter_by(email=email).first()
    
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    # Check if already a member
    if project.is_member(user.id):
        return jsonify({'error': 'User is already a project member'}), 400
    
    # Create membership
    member = ProjectMember(
        project_id=project_id,
        user_id=user.id,
        role=UserRole(data.get('role', 'member'))
    )
    
    try:
        db.session.add(member)
        log_activity(current_user.id, 'invite_member', project_id=project_id, 
                    metadata={'invited_user_id': user.id, 'invited_user_email': user.email})
        db.session.commit()
        
        # Emit real-time update
        from socketio_handlers import emit_project_update
        emit_project_update(project_id, {
            'type': 'member_added',
            'member': member.to_dict()
        })
        
        return jsonify({'member': member.to_dict()}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@projects_bp.route('/api/projects/<int:project_id>/members/<int:user_id>', methods=['DELETE'])
@login_required
def remove_project_member(project_id, user_id):
    """Remove a member from a project"""
    project = Project.query.get_or_404(project_id)
    if not current_user.has_permission('manage_project', project):
        return jsonify({'error': 'Unauthorized'}), 403
    
    member = ProjectMember.query.filter_by(project_id=project_id, user_id=user_id).first()
    if not member:
        return jsonify({'error': 'Member not found'}), 404
    
    try:
        db.session.delete(member)
        log_activity(current_user.id, 'remove_member', project_id=project_id,
                    metadata={'removed_user_id': user_id})
        db.session.commit()
        
        # Emit real-time update
        from socketio_handlers import emit_project_update
        emit_project_update(project_id, {
            'type': 'member_removed',
            'user_id': user_id
        })
        
        return jsonify({'message': 'Member removed successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# ==================== TASK ROUTES (CRUD) ====================

@tasks_bp.route('/api/tasks', methods=['GET'])
@login_required
def get_tasks():
    """Get tasks - supports project filter or my tasks (assigned to current user)"""
    project_id = request.args.get('project_id', type=int)
    status = request.args.get('status')
    assignee_id = request.args.get('assignee_id', type=int)
    my_tasks = request.args.get('my_tasks', 'false').lower() == 'true'
    
    query = Task.query
    
    # Filter by project
    if project_id:
        project = Project.query.get_or_404(project_id)
        if not project.is_member(current_user.id):
            return jsonify({'error': 'Unauthorized - not a project member'}), 403
        query = query.filter_by(project_id=project_id)
    elif my_tasks:
        # My Tasks: tasks assigned to current user (via assignee_id or TaskAssignee)
        query = query.filter(
            (Task.assignee_id == current_user.id) |
            (Task.id.in_(
                db.session.query(TaskAssignee.task_id).filter_by(user_id=current_user.id)
            ))
        )
    else:
        # Default: show tasks from projects user is member of
        project_ids = db.session.query(Project.id).filter(
            (Project.created_by == current_user.id) |
            (Project.id.in_(
                db.session.query(ProjectMember.project_id).filter_by(user_id=current_user.id)
            ))
        ).all()
        project_id_list = [p[0] for p in project_ids]
        query = query.filter(Task.project_id.in_(project_id_list))
    
    # Filter by status
    if status:
        try:
            status_enum = TaskStatus(status)
            query = query.filter_by(status=status_enum)
        except ValueError:
            pass
    
    # Filter by assignee
    if assignee_id:
        query = query.filter_by(assignee_id=assignee_id)
    
    tasks = query.order_by(Task.created_at.desc()).all()
    return jsonify({'tasks': [t.to_dict() for t in tasks]}), 200

@tasks_bp.route('/api/tasks', methods=['POST'])
@login_required
def create_task():
    """Create a new task - project_id is now required"""
    data = request.get_json()
    
    if not data or not data.get('title'):
        return jsonify({'error': 'Task title is required'}), 400
    
    if not data.get('project_id'):
        return jsonify({'error': 'project_id is required - all tasks must belong to a project'}), 400
    
    # Verify project membership
    project = Project.query.get_or_404(data['project_id'])
    if not project.is_member(current_user.id):
        return jsonify({'error': 'Unauthorized - not a project member'}), 403
    
    # Parse due date if provided
    due_date = None
    if data.get('due_date'):
        try:
            due_date = datetime.fromisoformat(data['due_date'].replace('Z', '+00:00'))
        except:
            return jsonify({'error': 'Invalid due date format'}), 400
    
    # Parse status and priority
    status = TaskStatus.TODO
    if data.get('status'):
        try:
            status = TaskStatus(data['status'])
        except ValueError:
            pass
    
    priority = Priority.MEDIUM
    if data.get('priority'):
        try:
            priority = Priority(data['priority'])
        except ValueError:
            pass
    
    task = Task(
        title=data['title'],
        description=data.get('description', ''),
        status=status,
        priority=priority,
        due_date=due_date,
        project_id=data['project_id'],  # Required
        creator_id=current_user.id,
        assignee_id=data.get('assignee_id')  # Legacy single assignee
    )
    
    try:
        db.session.add(task)
        db.session.flush()  # Get task.id before commit
        
        # Handle multi-assignee support
        assignee_ids = data.get('assignee_ids', [])
        if not assignee_ids and data.get('assignee_id'):
            assignee_ids = [data.get('assignee_id')]
        elif not assignee_ids:
            assignee_ids = [current_user.id]  # Default to creator
        
        # Create TaskAssignee records
        for user_id in assignee_ids:
            assignee = TaskAssignee(task_id=task.id, user_id=user_id)
            db.session.add(assignee)
        
        # Log activity
        log_activity(current_user.id, 'create_task', task_id=task.id, 
                    project_id=task.project_id, metadata={'title': task.title})
        
        db.session.commit()
        
        # Create notifications for assignees (all tagged members)
        from socketio_handlers import emit_task_update, emit_notification
        for user_id in assignee_ids:
            if user_id != current_user.id:
                notification = Notification(
                    user_id=user_id,
                    task_id=task.id,
                    message=f"New task '{task.title}' assigned to you in project '{project.name}'",
                    type='task_assigned'
                )
                db.session.add(notification)
                emit_notification(user_id, notification.to_dict())
        
        db.session.commit()
        
        # Trigger background job for notifications
        from tasks import send_task_notification
        send_task_notification.delay(task.id, 'created')
        
        # Emit real-time update to all assignees and project room
        for user_id in assignee_ids:
            emit_task_update(user_id, {
                'type': 'task_created',
                'task': task.to_dict()
            })
        
        # Emit to project room if task has project
        if task.project_id:
            from socketio_handlers import emit_project_update
            emit_project_update(task.project_id, {
                'type': 'task_created',
                'task': task.to_dict()
            })
        
        return jsonify({'task': task.to_dict()}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@tasks_bp.route('/api/tasks/<int:task_id>', methods=['GET'])
@login_required
def get_task(task_id):
    """Get a specific task with full details for modal"""
    task = Task.query.get_or_404(task_id)
    
    # Check authorization - must be project member
    project = Project.query.get_or_404(task.project_id)
    if not project.is_member(current_user.id):
        return jsonify({'error': 'Unauthorized - not a project member'}), 403
    
    # Get activity log for this task
    activities = ActivityLog.query.filter_by(task_id=task_id).order_by(
        ActivityLog.created_at.desc()
    ).limit(50).all()
    
    task_dict = task.to_dict()
    task_dict['activities'] = [a.to_dict() for a in activities]
    
    return jsonify({'task': task_dict}), 200

@tasks_bp.route('/api/tasks/<int:task_id>', methods=['PUT'])
@login_required
def update_task(task_id):
    """Update a task - including status change for Kanban board"""
    task = Task.query.get_or_404(task_id)
    
    # Check authorization - must be project member
    project = Project.query.get_or_404(task.project_id)
    if not project.is_member(current_user.id):
        return jsonify({'error': 'Unauthorized - not a project member'}), 403
    
    data = request.get_json()
    old_status = task.status
    old_assignee_ids = set(task.get_assignee_ids())
    
    # Update fields
    if data.get('title'):
        task.title = data['title']
    if data.get('description') is not None:
        task.description = data['description']
    if data.get('status'):
        try:
            task.status = TaskStatus(data['status'])
        except ValueError:
            pass
    if data.get('priority'):
        try:
            task.priority = Priority(data['priority'])
        except ValueError:
            pass
    if data.get('due_date') is not None:
        if data['due_date']:
            try:
                task.due_date = datetime.fromisoformat(data['due_date'].replace('Z', '+00:00'))
            except:
                return jsonify({'error': 'Invalid due date format'}), 400
        else:
            task.due_date = None
    if data.get('assignee_id') is not None:
        task.assignee_id = data['assignee_id']  # Legacy
    # Don't allow changing project_id (task must stay in its project)
    # if data.get('project_id') is not None:
    #     task.project_id = data['project_id']
    
    # Handle multi-assignee update
    if 'assignee_ids' in data:
        new_assignee_ids = set(data['assignee_ids'])
        # Remove old assignees
        TaskAssignee.query.filter_by(task_id=task.id).filter(
            ~TaskAssignee.user_id.in_(new_assignee_ids)
        ).delete(synchronize_session=False)
        # Add new assignees
        for user_id in new_assignee_ids:
            if not TaskAssignee.query.filter_by(task_id=task.id, user_id=user_id).first():
                assignee = TaskAssignee(task_id=task.id, user_id=user_id)
                db.session.add(assignee)
    
    task.updated_at = datetime.utcnow()
    
    try:
        # Log activity
        metadata = {}
        if old_status != task.status:
            metadata['old_status'] = old_status.value
            metadata['new_status'] = task.status.value
            log_activity(current_user.id, 'change_status', task_id=task.id, 
                        project_id=task.project_id, metadata=metadata)
        
        if 'assignee_ids' in data:
            new_assignee_ids = set(data['assignee_ids'])
            added = new_assignee_ids - old_assignee_ids
            removed = old_assignee_ids - new_assignee_ids
            if added:
                for user_id in added:
                    log_activity(current_user.id, 'assign_user', task_id=task.id,
                                project_id=task.project_id, metadata={'assigned_user_id': user_id})
            if removed:
                for user_id in removed:
                    log_activity(current_user.id, 'unassign_user', task_id=task.id,
                                project_id=task.project_id, metadata={'unassigned_user_id': user_id})
        
        log_activity(current_user.id, 'update_task', task_id=task.id, 
                    project_id=task.project_id, metadata={'title': task.title})
        
        db.session.commit()
        
        # Create notifications
        from socketio_handlers import emit_task_update, emit_notification
        current_assignee_ids = set(task.get_assignee_ids())
        
        if old_status != task.status:
            # Notify all assignees about status change
            for user_id in current_assignee_ids:
                notification = Notification(
                    user_id=user_id,
                    task_id=task.id,
                    message=f"Task '{task.title}' status changed to {task.status.value}",
                    type='status_changed'
                )
                db.session.add(notification)
                emit_notification(user_id, notification.to_dict())
        
        # Notify newly assigned users
        if 'assignee_ids' in data:
            new_assignee_ids = set(data['assignee_ids'])
            added = new_assignee_ids - old_assignee_ids
            for user_id in added:
                notification = Notification(
                    user_id=user_id,
                    task_id=task.id,
                    message=f"Task '{task.title}' assigned to you",
                    type='task_assigned'
                )
                db.session.add(notification)
                emit_notification(user_id, notification.to_dict())
        
        db.session.commit()
        
        # Emit real-time update
        user_ids = {task.creator_id} | current_assignee_ids | old_assignee_ids
        for user_id in user_ids:
            emit_task_update(user_id, {
                'type': 'task_updated',
                'task': task.to_dict()
            })
        
        # Emit status change event if status changed
        if old_status != task.status:
            for user_id in current_assignee_ids:
                emit_task_update(user_id, {
                    'type': 'status_changed',
                    'task': task.to_dict(),
                    'old_status': old_status.value,
                    'new_status': task.status.value
                })
        
        # Emit assignee change event if assignees changed
        if 'assignee_ids' in data:
            for user_id in current_assignee_ids | old_assignee_ids:
                emit_task_update(user_id, {
                    'type': 'assignee_changed',
                    'task': task.to_dict()
                })
        
        # Emit to project room
        if task.project_id:
            from socketio_handlers import emit_project_update
            emit_project_update(task.project_id, {
                'type': 'task_updated',
                'task': task.to_dict()
            })
        
        return jsonify({'task': task.to_dict()}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@tasks_bp.route('/api/tasks/<int:task_id>', methods=['DELETE'])
@login_required
def delete_task(task_id):
    """Delete a task"""
    task = Task.query.get_or_404(task_id)
    
    # Check authorization - must be project member (creator or project manager can delete)
    project = Project.query.get_or_404(task.project_id)
    if not project.is_member(current_user.id):
        return jsonify({'error': 'Unauthorized - not a project member'}), 403
    
    # Only creator or project manager can delete
    if task.creator_id != current_user.id and not current_user.has_permission('manage_project', project):
        return jsonify({'error': 'Unauthorized - only creator or project manager can delete'}), 403
    
    try:
        # Log activity before deletion
        log_activity(current_user.id, 'delete_task', task_id=task.id,
                    project_id=task.project_id, metadata={'title': task.title})
        
        # Emit real-time update before deletion
        from socketio_handlers import emit_task_update, emit_project_update
        assignee_ids = task.get_assignee_ids()
        for user_id in assignee_ids:
            emit_task_update(user_id, {
                'type': 'task_deleted',
                'task_id': task.id
            })
        
        # Emit to project room
        if task.project_id:
            emit_project_update(task.project_id, {
                'type': 'task_deleted',
                'task_id': task.id
            })
        
        db.session.delete(task)
        db.session.commit()
        return jsonify({'message': 'Task deleted successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@tasks_bp.route('/api/tasks/<int:task_id>/assign', methods=['POST'])
@login_required
def assign_task(task_id):
    """Assign user(s) to a task - supports multi-assignee"""
    task = Task.query.get_or_404(task_id)
    
    # Check authorization - must be creator or project member
    if task.creator_id != current_user.id:
        if task.project_id:
            project = Project.query.get(task.project_id)
            if not project or not project.is_member(current_user.id):
                return jsonify({'error': 'Unauthorized'}), 403
        else:
            return jsonify({'error': 'Unauthorized'}), 403
    
    data = request.get_json()
    assignee_ids = data.get('assignee_ids', [])
    if not assignee_ids:
        return jsonify({'error': 'assignee_ids required'}), 400
    
    try:
        added_users = []
        for user_id in assignee_ids:
            # Check if already assigned
            if not TaskAssignee.query.filter_by(task_id=task.id, user_id=user_id).first():
                assignee = TaskAssignee(task_id=task.id, user_id=user_id)
                db.session.add(assignee)
                added_users.append(user_id)
                
                # Log activity
                log_activity(current_user.id, 'assign_user', task_id=task.id,
                            project_id=task.project_id, metadata={'assigned_user_id': user_id})
                
                # Create notification
                notification = Notification(
                    user_id=user_id,
                    task_id=task.id,
                    message=f"Task '{task.title}' assigned to you",
                    type='task_assigned'
                )
                db.session.add(notification)
        
        db.session.commit()
        
        # Emit real-time updates
        from socketio_handlers import emit_task_update, emit_notification
        for user_id in added_users:
            emit_task_update(user_id, {
                'type': 'task_assigned',
                'task': task.to_dict()
            })
            notification = Notification.query.filter_by(
                user_id=user_id, task_id=task.id, type='task_assigned'
            ).order_by(Notification.created_at.desc()).first()
            if notification:
                emit_notification(user_id, notification.to_dict())
        
        return jsonify({'task': task.to_dict()}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@tasks_bp.route('/api/tasks/<int:task_id>/unassign', methods=['POST'])
@login_required
def unassign_task(task_id):
    """Unassign user(s) from a task"""
    task = Task.query.get_or_404(task_id)
    
    data = request.get_json()
    user_id = data.get('user_id')
    if not user_id:
        return jsonify({'error': 'user_id required'}), 400
    
    # Check authorization - user can unassign themselves or creator/project manager can unassign anyone
    if user_id != current_user.id and task.creator_id != current_user.id:
        if task.project_id:
            project = Project.query.get(task.project_id)
            if not project or not current_user.has_permission('manage_project', project):
                return jsonify({'error': 'Unauthorized'}), 403
        else:
            return jsonify({'error': 'Unauthorized'}), 403
    
    assignee = TaskAssignee.query.filter_by(task_id=task.id, user_id=user_id).first()
    if not assignee:
        return jsonify({'error': 'User is not assigned to this task'}), 404
    
    try:
        # Log activity
        log_activity(current_user.id, 'unassign_user', task_id=task.id,
                    project_id=task.project_id, metadata={'unassigned_user_id': user_id})
        
        db.session.delete(assignee)
        db.session.commit()
        
        # Emit real-time update
        from socketio_handlers import emit_task_update
        emit_task_update(user_id, {
            'type': 'task_unassigned',
            'task': task.to_dict()
        })
        
        # Emit to all assignees
        for assignee_user_id in task.get_assignee_ids():
            emit_task_update(assignee_user_id, {
                'type': 'assignee_changed',
                'task': task.to_dict()
            })
        
        return jsonify({'message': 'User unassigned successfully', 'task': task.to_dict()}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# ==================== NOTIFICATION ROUTES ====================

@notifications_bp.route('/api/notifications', methods=['GET'])
@login_required
def get_notifications():
    """Get all notifications for current user"""
    is_read = request.args.get('is_read')
    
    query = Notification.query.filter_by(user_id=current_user.id)
    
    if is_read is not None:
        query = query.filter_by(is_read=is_read.lower() == 'true')
    
    notifications = query.order_by(Notification.created_at.desc()).all()
    return jsonify({'notifications': [n.to_dict() for n in notifications]}), 200

@notifications_bp.route('/api/notifications/<int:notification_id>/read', methods=['PUT'])
@login_required
def mark_notification_read(notification_id):
    """Mark a notification as read"""
    notification = Notification.query.get_or_404(notification_id)
    
    if notification.user_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    notification.is_read = True
    db.session.commit()
    
    return jsonify({'notification': notification.to_dict()}), 200

@notifications_bp.route('/api/notifications/read-all', methods=['PUT'])
@login_required
def mark_all_notifications_read():
    """Mark all notifications as read"""
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update({'is_read': True})
    db.session.commit()
    
    return jsonify({'message': 'All notifications marked as read'}), 200

# ==================== ACTIVITY LOG ROUTES ====================

@activity_bp.route('/api/tasks/<int:task_id>/activities', methods=['GET'])
@login_required
def get_task_activities(task_id):
    """Get activity log for a specific task"""
    task = Task.query.get_or_404(task_id)
    
    # Check authorization
    if task.creator_id != current_user.id and task.assignee_id != current_user.id:
        if task.project_id:
            project = Project.query.get(task.project_id)
            if not project or not project.is_member(current_user.id):
                return jsonify({'error': 'Unauthorized'}), 403
        else:
            return jsonify({'error': 'Unauthorized'}), 403
    
    activities = ActivityLog.query.filter_by(task_id=task_id).order_by(
        ActivityLog.created_at.desc()
    ).all()
    
    return jsonify({'activities': [a.to_dict() for a in activities]}), 200

@activity_bp.route('/api/projects/<int:project_id>/activities', methods=['GET'])
@login_required
def get_project_activities(project_id):
    """Get activity log for a specific project"""
    project = Project.query.get_or_404(project_id)
    if not project.is_member(current_user.id):
        return jsonify({'error': 'Unauthorized - not a project member'}), 403
    
    activities = ActivityLog.query.filter_by(project_id=project_id).order_by(
        ActivityLog.created_at.desc()
    ).limit(100).all()  # Limit to last 100 activities
    
    return jsonify({'activities': [a.to_dict() for a in activities]}), 200

# ==================== KANBAN BOARD ROUTES ====================

@tasks_bp.route('/api/tasks/<int:task_id>/move', methods=['PUT'])
@login_required
def move_task(task_id):
    """Move task to new status (for Kanban drag & drop)"""
    task = Task.query.get_or_404(task_id)
    
    # Check authorization
    project = Project.query.get_or_404(task.project_id)
    if not project.is_member(current_user.id):
        return jsonify({'error': 'Unauthorized - not a project member'}), 403
    
    data = request.get_json()
    new_status = data.get('status')
    
    if not new_status:
        return jsonify({'error': 'status is required'}), 400
    
    try:
        status_enum = TaskStatus(new_status)
    except ValueError:
        return jsonify({'error': 'Invalid status'}), 400
    
    old_status = task.status
    task.status = status_enum
    task.updated_at = datetime.utcnow()
    
    try:
        # Log activity
        log_activity(current_user.id, 'change_status', task_id=task.id,
                    project_id=task.project_id, 
                    metadata={'old_status': old_status.value, 'new_status': new_status})
        
        # Get all assignees (including creator if assigned)
        assignee_ids = set(task.get_assignee_ids())
        if task.assignee_id:
            assignee_ids.add(task.assignee_id)
        assignee_ids.add(task.creator_id)  # Always notify creator
        
        # Create notifications for all assignees when status changes
        from socketio_handlers import emit_task_update, emit_project_update, emit_notification
        
        status_messages = {
            'todo': 'moved to To Do',
            'in_progress': 'moved to In Progress',
            'review': 'moved to Review',
            'done': 'completed'
        }
        
        message = status_messages.get(new_status, f'status changed to {new_status}')
        
        # ========== MODULE 1: Create notifications for ALL project members ==========
        # Get all project members (not just assignees)
        project_member_ids = set([project.created_by])
        project_members = ProjectMember.query.filter_by(project_id=task.project_id).all()
        project_member_ids.update([m.user_id for m in project_members])
        
        # Also include assignees
        all_notify_user_ids = project_member_ids | assignee_ids
        
        notifications_created = []
        for user_id in all_notify_user_ids:
            if user_id != current_user.id:  # Don't notify the person who made the change
                notification = Notification(
                    user_id=user_id,
                    task_id=task.id,
                    message=f"Task '{task.title}' {message} in project '{project.name}'",
                    type='status_changed'
                )
                db.session.add(notification)
                notifications_created.append((user_id, notification))
        
        print(f"[DEBUG] Created {len(notifications_created)} notifications for project members")
        
        # Commit notifications to database first
        db.session.commit()
        print(f"[DEBUG] Notifications committed to database")
        
        # ========== MODULE 2: Calculate progress (after DB commit) ==========
        # Refresh project from DB to get latest task counts
        db.session.refresh(project)
        progress = project.get_progress()
        
        # ========== MODULE 3: Emit notifications to users ==========
        # Emit notifications after commit (so they have IDs)
        print(f"[DEBUG] Emitting {len(notifications_created)} notifications")
        for user_id, notification in notifications_created:
            print(f"[DEBUG] Emitting notification to user {user_id}: {notification.message}")
            emit_notification(user_id, notification.to_dict())
        
        # ========== MODULE 4: Emit task updates to assignees ==========
        for user_id in assignee_ids:
            emit_task_update(user_id, {
                'type': 'status_changed',
                'task': task.to_dict(),
                'old_status': old_status.value,
                'new_status': new_status
            })
        
        # ========== MODULE 5: Emit project update with progress ==========
        # Emit to project room with progress update (for all project members)
        emit_project_update(task.project_id, {
            'type': 'task_moved',
            'project_id': task.project_id,
            'task': task.to_dict(),
            'old_status': old_status.value,
            'new_status': new_status,
            'progress': progress  # Include progress in update
        })
        
        # Return response with progress for immediate update
        return jsonify({
            'task': task.to_dict(),
            'progress': progress
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

