from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from enum import Enum

db = SQLAlchemy()

class TaskStatus(Enum):
    """Task status enumeration"""
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    REVIEW = "review"
    DONE = "done"

class Priority(Enum):
    """Task priority enumeration"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"

class UserRole(Enum):
    """User role enumeration"""
    ADMIN = "admin"
    PROJECT_MANAGER = "project-manager"
    MEMBER = "member"

class ProjectVisibility(Enum):
    """Project visibility enumeration"""
    PUBLIC = "PUBLIC"
    PRIVATE = "PRIVATE"

class ProjectMemberRole(Enum):
    """Project member role enumeration"""
    ADMIN = "admin"  # Highest permission
    LEAD = "lead"    # Project lead
    MEMBER = "member"  # Regular member

class User(UserMixin, db.Model):
    """User model for authentication"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    name = db.Column(db.String(100))  # Full name for profile
    avatar = db.Column(db.String(500))  # Avatar URL
    timezone = db.Column(db.String(50), default='UTC')  # User timezone
    role = db.Column(db.Enum(UserRole), default=UserRole.MEMBER, nullable=False)  # User role
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    tasks = db.relationship('Task', backref='assignee_user', lazy='dynamic', foreign_keys='Task.assignee_id')
    created_tasks = db.relationship('Task', backref='creator_user', lazy='dynamic', foreign_keys='Task.creator_id')
    notifications = db.relationship('Notification', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    project_memberships = db.relationship('ProjectMember', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    task_assignments = db.relationship('TaskAssignee', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    activities = db.relationship('ActivityLog', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    
    def set_password(self, password):
        """Hash and set password"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check password against hash"""
        return check_password_hash(self.password_hash, password)
    
    def has_permission(self, permission_type, resource=None):
        """Check if user has permission for an action"""
        if self.role == UserRole.ADMIN:
            return True
        if permission_type == 'manage_project' and resource:
            # Project manager or creator can manage
            if isinstance(resource, Project):
                return resource.created_by == self.id or self.role == UserRole.PROJECT_MANAGER
        return True  # Default: members can perform basic actions
    
    def to_dict(self):
        """Convert user to dictionary"""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'name': self.name,
            'avatar': self.avatar,
            'timezone': self.timezone,
            'role': self.role.value.upper() if self.role else None,  # Always return uppercase
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class Project(db.Model):
    """Project model"""
    __tablename__ = 'projects'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    visibility = db.Column(db.Enum(ProjectVisibility), default=ProjectVisibility.PRIVATE, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    tasks = db.relationship('Task', backref='project', lazy='dynamic', cascade='all, delete-orphan')
    creator = db.relationship('User', foreign_keys=[created_by])
    members = db.relationship('ProjectMember', backref='project', lazy='dynamic', cascade='all, delete-orphan')
    activities = db.relationship('ActivityLog', backref='project', lazy='dynamic', cascade='all, delete-orphan')
    
    def is_member(self, user_id):
        """Check if user is a member of this project"""
        if self.created_by == user_id:
            return True
        return ProjectMember.query.filter_by(project_id=self.id, user_id=user_id).first() is not None
    
    def can_view(self, user_id):
        """Check if user can view this project"""
        if self.visibility == ProjectVisibility.PUBLIC:
            return True
        return self.is_member(user_id)
    
    def get_progress(self):
        """Calculate project progress based on tasks"""
        total_tasks = self.tasks.count()
        if total_tasks == 0:
            return {
                'total': 0,
                'completed': 0,
                'in_progress': 0,
                'not_started': 0,
                'completed_percent': 0,
                'in_progress_percent': 0,
                'not_started_percent': 0
            }
        
        completed = self.tasks.filter_by(status=TaskStatus.DONE).count()
        in_progress = self.tasks.filter(
            Task.status.in_([TaskStatus.IN_PROGRESS, TaskStatus.REVIEW])
        ).count()
        not_started = self.tasks.filter_by(status=TaskStatus.TODO).count()
        
        return {
            'total': total_tasks,
            'completed': completed,
            'in_progress': in_progress,
            'not_started': not_started,
            'completed_percent': round((completed / total_tasks) * 100, 1),
            'in_progress_percent': round((in_progress / total_tasks) * 100, 1),
            'not_started_percent': round((not_started / total_tasks) * 100, 1)
        }
    
    def get_member_role(self, user_id):
        """Get user's role in this project"""
        if self.created_by == user_id:
            return ProjectMemberRole.ADMIN.value
        member = ProjectMember.query.filter_by(project_id=self.id, user_id=user_id).first()
        if member:
            return member.role.value if member.role else ProjectMemberRole.MEMBER.value
        return None
    
    def to_dict(self):
        """Convert project to dictionary"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'created_by': self.created_by,
            'visibility': self.visibility.value if self.visibility else 'private',
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'task_count': self.tasks.count(),
            'member_count': self.members.count() + 1,  # +1 for creator
            'progress': self.get_progress()
        }

class Task(db.Model):
    """Task model with CRUD support"""
    __tablename__ = 'tasks'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.Enum(TaskStatus), default=TaskStatus.TODO, nullable=False)
    priority = db.Column(db.Enum(Priority), default=Priority.MEDIUM, nullable=False)
    due_date = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Foreign keys - project_id is now required (no standalone tasks)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False)
    creator_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    assignee_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # Legacy single assignee
    
    # Relationships
    assignees = db.relationship('TaskAssignee', backref='task', lazy='dynamic', cascade='all, delete-orphan')
    activities = db.relationship('ActivityLog', backref='task', lazy='dynamic', cascade='all, delete-orphan')
    
    def get_assignee_ids(self):
        """Get all assignee IDs (from many-to-many relationship)"""
        return [ta.user_id for ta in self.assignees.all()]
    
    def to_dict(self):
        """Convert task to dictionary"""
        assignee_list = [ta.user.to_dict() for ta in self.assignees.all()]
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status.value if self.status else None,
            'priority': self.priority.value if self.priority else None,
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'project_id': self.project_id,
            'creator_id': self.creator_id,
            'assignee_id': self.assignee_id,  # Legacy field
            'assignees': assignee_list,  # New multi-assignee field
            'assignee': self.assignee_user.to_dict() if self.assignee_user else None,  # Legacy
            'creator': self.creator_user.to_dict() if self.creator_user else None
        }

class Notification(db.Model):
    """Notification model for real-time updates"""
    __tablename__ = 'notifications'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'), nullable=True)
    message = db.Column(db.String(500), nullable=False)
    type = db.Column(db.String(50), nullable=False)  # 'task_created', 'task_updated', 'task_assigned', etc.
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    task = db.relationship('Task', foreign_keys=[task_id])
    
    def to_dict(self):
        """Convert notification to dictionary"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'task_id': self.task_id,
            'message': self.message,
            'type': self.type,
            'is_read': self.is_read,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class ProjectMember(db.Model):
    """Project membership model - many-to-many relationship"""
    __tablename__ = 'project_members'
    
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    role = db.Column(db.Enum(ProjectMemberRole), default=ProjectMemberRole.MEMBER, nullable=False)
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Unique constraint: user can only be member once per project
    __table_args__ = (db.UniqueConstraint('project_id', 'user_id', name='_project_user_uc'),)
    
    def has_permission(self, action):
        """Check if member has permission for an action"""
        if self.role == ProjectMemberRole.ADMIN:
            return True
        if action in ['edit_project', 'delete_project', 'manage_members']:
            return self.role == ProjectMemberRole.LEAD
        return True  # Members can view and create tasks
    
    def to_dict(self):
        """Convert project member to dictionary"""
        return {
            'id': self.id,
            'project_id': self.project_id,
            'user_id': self.user_id,
            'user': self.user.to_dict() if self.user else None,
            'role': self.role.value if self.role else 'member',
            'joined_at': self.joined_at.isoformat() if self.joined_at else None
        }

class TaskAssignee(db.Model):
    """Task assignment model - many-to-many relationship for multi-assignee support"""
    __tablename__ = 'task_assignees'
    
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    assigned_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Unique constraint: user can only be assigned once per task
    __table_args__ = (db.UniqueConstraint('task_id', 'user_id', name='_task_user_uc'),)
    
    def to_dict(self):
        """Convert task assignee to dictionary"""
        return {
            'id': self.id,
            'task_id': self.task_id,
            'user_id': self.user_id,
            'user': self.user.to_dict() if self.user else None,
            'assigned_at': self.assigned_at.isoformat() if self.assigned_at else None
        }

class ActivityLog(db.Model):
    """Activity log / audit trail model"""
    __tablename__ = 'activity_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'), nullable=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=True)
    action = db.Column(db.String(50), nullable=False)  # 'create_task', 'update_task', 'delete_task', 'change_status', 'assign_user', 'unassign_user'
    activity_metadata = db.Column(db.Text)  # JSON string for additional data (renamed from 'metadata' to avoid SQLAlchemy reserved word)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert activity log to dictionary"""
        import json
        metadata_dict = {}
        if self.activity_metadata:
            try:
                metadata_dict = json.loads(self.activity_metadata)
            except:
                metadata_dict = {'raw': self.activity_metadata}
        
        return {
            'id': self.id,
            'user_id': self.user_id,
            'user': self.user.to_dict() if self.user else None,
            'task_id': self.task_id,
            'project_id': self.project_id,
            'action': self.action,
            'metadata': metadata_dict,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

