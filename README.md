# Project Management Tool with Real-Time Updates

A comprehensive web application for team task management built with Python Flask backend and modern frontend technologies. Features include user authentication, task CRUD operations, real-time updates via WebSockets, background job processing, and external API integration capabilities.

## Features

### Core Features
- **User Authentication**: Secure registration and login system with Flask-Login
- **Task Management (CRUD)**: Create, read, update, and delete tasks with full validation
- **Project Management**: Organize tasks into projects
- **Status Tracking**: Track task status (To Do, In Progress, Review, Done)
- **Priority Levels**: Assign priority levels (Low, Medium, High, Urgent)
- **Due Dates**: Set and track task due dates with visual indicators
- **Real-Time Updates**: WebSocket-based real-time notifications using Flask-SocketIO
- **Notification System**: In-app notifications for task changes and assignments

### Advanced Features
- **Background Jobs**: Celery integration for asynchronous task processing
- **Scheduled Tasks**: Automatic checking of tasks due soon
- **External API Integration**: Framework for email notifications and calendar integration
- **RESTful API**: Clean REST API design following best practices
- **ORM**: SQLAlchemy for database operations (Active Record pattern)
- **Responsive UI**: Bootstrap 5 for modern, mobile-friendly interface

## Technology Stack

### Backend
- **Flask**: Web framework
- **SQLAlchemy**: ORM for database operations
- **Flask-Login**: User session management
- **Flask-SocketIO**: WebSocket support for real-time updates
- **Celery**: Distributed task queue for background jobs
- **Redis**: Message broker for Celery
- **Flask-CORS**: Cross-origin resource sharing

### Frontend
- **HTML5/CSS3**: Modern web standards
- **Bootstrap 5**: Responsive UI framework
- **JavaScript (ES6+)**: Client-side logic
- **Socket.IO Client**: Real-time WebSocket communication

## Project Structure

```
projectms/
├── backend/
│   ├── app.py                 # Main Flask application
│   ├── models.py              # SQLAlchemy models (User, Task, Project, Notification)
│   ├── routes.py              # RESTful API routes
│   ├── auth.py                # Authentication routes
│   ├── socketio_handlers.py   # WebSocket event handlers
│   ├── tasks.py               # Celery background tasks
│   ├── config.py              # Configuration management
│   └── requirements.txt       # Python dependencies
├── frontend/
│   ├── index.html             # Main HTML file
│   ├── app.js                 # JavaScript application logic
│   └── styles.css             # Custom CSS styles
└── README.md                  # This file
```

## Installation & Setup

### Prerequisites
- Python 3.8 or higher
- Redis server (for Celery)
- pip (Python package manager)

### Step 1: Install Python Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### Step 2: Install and Start Redis

**On Ubuntu/Debian:**
```bash
sudo apt-get install redis-server
sudo systemctl start redis
```

**On macOS:**
```bash
brew install redis
brew services start redis
```

**On Windows:**
Download and install Redis from: https://redis.io/download

### Step 3: Configure Environment Variables (Optional)

Create a `.env` file in the `backend` directory:

```env
SECRET_KEY=your-secret-key-here
DATABASE_URL=sqlite:///projectms.db
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0

# Optional: Email API configuration
EMAIL_API_URL=https://api.emailservice.com/send
EMAIL_API_KEY=your-email-api-key

# Optional: Calendar API configuration
CALENDAR_API_URL=https://api.calendar.com/events
CALENDAR_API_KEY=your-calendar-api-key
```

### Step 4: Initialize Database

The database will be automatically created when you first run the application.

### Step 5: Start Celery Worker (for background jobs)

Open a new terminal window:

```bash
cd backend
celery -A tasks.celery worker --loglevel=info
```

### Step 6: Start Celery Beat (for scheduled tasks - optional)

Open another terminal window:

```bash
cd backend
celery -A tasks.celery beat --loglevel=info
```

### Step 7: Start Flask Application

```bash
cd backend
python app.py
```

The application will be available at: `http://localhost:5000`

## Usage

### Getting Started

1. **Register a New Account**: Click on "Register" tab and create an account
2. **Login**: Use your credentials to login
3. **Create a Project**: Navigate to "Projects" and create your first project
4. **Create Tasks**: Go to "Tasks" and create tasks with due dates and priorities
5. **Real-Time Updates**: Open the application in multiple browser windows to see real-time updates

### API Endpoints

#### Authentication
- `POST /api/register` - Register new user
- `POST /api/login` - User login
- `POST /api/logout` - User logout
- `GET /api/current_user` - Get current user info

#### Tasks (CRUD)
- `GET /api/tasks` - Get all tasks (with optional filters)
- `POST /api/tasks` - Create new task
- `GET /api/tasks/<id>` - Get specific task
- `PUT /api/tasks/<id>` - Update task
- `DELETE /api/tasks/<id>` - Delete task

#### Projects
- `GET /api/projects` - Get all projects
- `POST /api/projects` - Create new project
- `GET /api/projects/<id>` - Get specific project
- `PUT /api/projects/<id>` - Update project
- `DELETE /api/projects/<id>` - Delete project

#### Notifications
- `GET /api/notifications` - Get all notifications
- `PUT /api/notifications/<id>/read` - Mark notification as read
- `PUT /api/notifications/read-all` - Mark all as read

### WebSocket Events

#### Client → Server
- `connect` - Connect to WebSocket server
- `join_project` - Join a project room for updates
- `leave_project` - Leave a project room

#### Server → Client
- `connected` - Connection confirmation
- `task_update` - Real-time task updates
- `notification` - New notification received

## Framework Conventions Applied

### Active Record Pattern
- SQLAlchemy models follow Active Record pattern
- Models contain business logic and database operations
- Relationships defined using SQLAlchemy relationships

### RESTful Routes
- All API endpoints follow REST conventions
- Proper HTTP methods (GET, POST, PUT, DELETE)
- Resource-based URL structure
- JSON request/response format

### Code Organization
- Blueprint-based route organization
- Separation of concerns (models, routes, handlers)
- Configuration management
- Application factory pattern

## Advanced Features Implementation

### Background Jobs (Celery)
- Asynchronous task notifications
- Scheduled due date checking
- Email notification processing
- Calendar integration tasks

### External API Integration
- Email service integration framework
- Calendar API integration framework
- Configurable via environment variables
- Graceful fallback when services not configured

### Real-Time Updates
- WebSocket connections per user
- Room-based broadcasting for projects
- Automatic reconnection handling
- Real-time notification delivery

## Development

### Running in Development Mode

```bash
# Terminal 1: Flask app
cd backend
python app.py

# Terminal 2: Celery worker
cd backend
celery -A tasks.celery worker --loglevel=info

# Terminal 3: Celery beat (optional, for scheduled tasks)
cd backend
celery -A tasks.celery beat --loglevel=info
```

### Database Migrations

For production, consider using Flask-Migrate:

```bash
pip install flask-migrate
flask db init
flask db migrate -m "Initial migration"
flask db upgrade
```

## Production Deployment

### Security Considerations
1. Change `SECRET_KEY` in production
2. Use environment variables for sensitive data
3. Enable HTTPS
4. Configure CORS properly
5. Use a production WSGI server (e.g., Gunicorn)

### Production Server Setup

```bash
pip install gunicorn
gunicorn -w 4 -k eventlet -b 0.0.0.0:5000 app:app
```

### Environment Variables for Production

```env
FLASK_ENV=production
SECRET_KEY=<strong-random-secret-key>
DATABASE_URL=postgresql://user:password@localhost/projectms
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

## Troubleshooting

### Redis Connection Error
- Ensure Redis is running: `redis-cli ping` (should return PONG)
- Check Redis URL in configuration

### WebSocket Connection Issues
- Ensure Flask-SocketIO and eventlet are installed
- Check CORS settings
- Verify Socket.IO client version compatibility

### Celery Tasks Not Running
- Ensure Redis is running
- Check Celery worker is started
- Verify broker URL configuration

## License

This project is developed for educational purposes.

## Author

Project Management Tool - Academic Project

