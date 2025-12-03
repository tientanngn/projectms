from celery import Celery
from models import db, Task, Notification, User, TaskStatus
from datetime import datetime, timedelta
import requests
import os

# Initialize Celery
celery = Celery('tasks')

# Configure Celery
celery.conf.broker_url = os.environ.get('CELERY_BROKER_URL', 'redis://localhost:6379/0')
celery.conf.result_backend = os.environ.get('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')
celery.conf.task_serializer = 'json'
celery.conf.accept_content = ['json']
celery.conf.result_serializer = 'json'
celery.conf.timezone = 'UTC'
celery.conf.enable_utc = True

@celery.task(name='tasks.send_task_notification')
def send_task_notification(task_id, event_type):
    """
    Background job to send task notifications
    This demonstrates advanced framework techniques (background jobs)
    """
    from app import app
    
    with app.app_context():
        task = Task.query.get(task_id)
        if not task:
            return {'status': 'error', 'message': 'Task not found'}
        
        # Create notification
        user_id = task.assignee_id or task.creator_id
        if not user_id:
            return {'status': 'error', 'message': 'No user to notify'}
        
        messages = {
            'created': f"New task '{task.title}' has been created",
            'updated': f"Task '{task.title}' has been updated",
            'assigned': f"Task '{task.title}' has been assigned to you",
            'due_soon': f"Task '{task.title}' is due soon"
        }
        
        notification = Notification(
            user_id=user_id,
            task_id=task.id,
            message=messages.get(event_type, f"Task '{task.title}' notification"),
            type=f'task_{event_type}'
        )
        
        try:
            db.session.add(notification)
            db.session.commit()
            
            # Send real-time notification via WebSocket
            # Import here to avoid circular dependency
            from socketio_handlers import emit_notification
            emit_notification(user_id, notification.to_dict())
            
            # External API integration: Send email notification (if configured)
            send_email_notification.delay(user_id, task.id, event_type)
            
            return {'status': 'success', 'notification_id': notification.id}
        except Exception as e:
            db.session.rollback()
            return {'status': 'error', 'message': str(e)}

@celery.task(name='tasks.check_due_dates')
def check_due_dates():
    """
    Periodic task to check for tasks due soon
    This runs as a scheduled background job
    """
    from app import app
    
    with app.app_context():
        # Find tasks due in the next 24 hours
        now = datetime.utcnow()
        tomorrow = now + timedelta(hours=24)
        
        tasks_due_soon = Task.query.filter(
            Task.due_date >= now,
            Task.due_date <= tomorrow,
            Task.status != TaskStatus.DONE
        ).all()
        
        notifications_created = 0
        for task in tasks_due_soon:
            user_id = task.assignee_id or task.creator_id
            if user_id:
                # Check if notification already exists
                existing = Notification.query.filter_by(
                    user_id=user_id,
                    task_id=task.id,
                    type='task_due_soon'
                ).first()
                
                if not existing:
                    notification = Notification(
                        user_id=user_id,
                        task_id=task.id,
                        message=f"Task '{task.title}' is due soon ({task.due_date.strftime('%Y-%m-%d %H:%M')})",
                        type='task_due_soon'
                    )
                    db.session.add(notification)
                    # Import here to avoid circular dependency
                    from socketio_handlers import emit_notification
                    emit_notification(user_id, notification.to_dict())
                    notifications_created += 1
        
        db.session.commit()
        return {'status': 'success', 'notifications_created': notifications_created}

@celery.task(name='tasks.send_email_notification')
def send_email_notification(user_id, task_id, event_type):
    """
    External API integration: Send email notification
    This demonstrates integration with external services
    """
    from app import app
    
    with app.app_context():
        user = User.query.get(user_id)
        task = Task.query.get(task_id)
        
        if not user or not task:
            return {'status': 'error', 'message': 'User or task not found'}
        
        # Example: Integration with external email API (e.g., SendGrid, Mailgun)
        # For demonstration, we'll use a mock API call
        email_api_url = os.environ.get('EMAIL_API_URL')
        email_api_key = os.environ.get('EMAIL_API_KEY')
        
        if email_api_url and email_api_key:
            try:
                payload = {
                    'to': user.email,
                    'subject': f'Task Update: {task.title}',
                    'body': f"Task '{task.title}' has been {event_type}. Status: {task.status.value}"
                }
                
                headers = {
                    'Authorization': f'Bearer {email_api_key}',
                    'Content-Type': 'application/json'
                }
                
                # Uncomment when actual email service is configured
                # response = requests.post(email_api_url, json=payload, headers=headers)
                # return {'status': 'success', 'email_sent': response.status_code == 200}
                
                # For now, just log (in production, integrate with actual email service)
                print(f"Email notification would be sent to {user.email} for task {task.title}")
                return {'status': 'success', 'email_sent': False, 'note': 'Email service not configured'}
            except Exception as e:
                return {'status': 'error', 'message': str(e)}
        else:
            return {'status': 'skipped', 'message': 'Email API not configured'}

@celery.task(name='tasks.integrate_calendar')
def integrate_calendar(task_id, action='create'):
    """
    External API integration: Calendar integration
    This demonstrates integration with calendar APIs (Google Calendar, Outlook, etc.)
    """
    from app import app
    
    with app.app_context():
        task = Task.query.get(task_id)
        if not task or not task.due_date:
            return {'status': 'error', 'message': 'Task not found or no due date'}
        
        calendar_api_url = os.environ.get('CALENDAR_API_URL')
        calendar_api_key = os.environ.get('CALENDAR_API_KEY')
        
        if calendar_api_url and calendar_api_key:
            try:
                payload = {
                    'title': task.title,
                    'description': task.description,
                    'start': task.due_date.isoformat(),
                    'end': (task.due_date + timedelta(hours=1)).isoformat()
                }
                
                headers = {
                    'Authorization': f'Bearer {calendar_api_key}',
                    'Content-Type': 'application/json'
                }
                
                # Uncomment when actual calendar service is configured
                # if action == 'create':
                #     response = requests.post(calendar_api_url, json=payload, headers=headers)
                # elif action == 'update':
                #     response = requests.put(f"{calendar_api_url}/{task_id}", json=payload, headers=headers)
                # elif action == 'delete':
                #     response = requests.delete(f"{calendar_api_url}/{task_id}", headers=headers)
                
                print(f"Calendar event would be {action}d for task {task.title}")
                return {'status': 'success', 'calendar_synced': False, 'note': 'Calendar service not configured'}
            except Exception as e:
                return {'status': 'error', 'message': str(e)}
        else:
            return {'status': 'skipped', 'message': 'Calendar API not configured'}

