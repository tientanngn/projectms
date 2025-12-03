# Quick Start Guide

## Prerequisites Check

1. **Python 3.8+** installed
   ```bash
   python3 --version
   ```

2. **Redis** installed and running
   ```bash
   redis-cli ping
   # Should return: PONG
   ```

## Installation Steps

### 1. Install Python Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 2. Start Redis (if not already running)

**Linux:**
```bash
sudo systemctl start redis
```

**macOS:**
```bash
brew services start redis
```

**Windows:**
Download and run Redis from: https://redis.io/download

### 3. Start the Application

**Option A: Using the startup script**
```bash
cd backend
./run.sh
```

**Option B: Manual startup (3 terminals)**

Terminal 1 - Flask App:
```bash
cd backend
python app.py
```

Terminal 2 - Celery Worker:
```bash
cd backend
celery -A tasks.celery worker --loglevel=info
```

Terminal 3 - Celery Beat (optional, for scheduled tasks):
```bash
cd backend
celery -A tasks.celery beat --loglevel=info
```

### 4. Access the Application

Open your browser and navigate to:
```
http://localhost:5000
```

## First Steps

1. **Register** a new account
2. **Login** with your credentials
3. **Create a Project** from the Projects page
4. **Create Tasks** from the Tasks page
5. **Test Real-Time Updates**: Open the app in two browser windows and create/update a task in one - see it update in real-time in the other!

## Troubleshooting

### Port 5000 already in use
Change the port in `backend/app.py`:
```python
socketio.run(app, host='0.0.0.0', port=5001, debug=True)
```

### Redis connection error
- Ensure Redis is running: `redis-cli ping`
- Check Redis URL in `backend/config.py`

### Module not found errors
- Ensure you're in the `backend` directory
- Verify all dependencies are installed: `pip list`

### WebSocket connection issues
- Check browser console for errors
- Ensure Flask-SocketIO is installed: `pip show flask-socketio`
- Try refreshing the page

## Features to Test

✅ User registration and login
✅ Create, edit, delete tasks
✅ Set task priorities and due dates
✅ Create and manage projects
✅ Real-time updates (open in multiple windows)
✅ Notifications system
✅ Task filtering and search
✅ Dashboard statistics

## Next Steps

- Configure email API for email notifications (see README.md)
- Configure calendar API for calendar integration (see README.md)
- Customize the UI in `frontend/styles.css`
- Add more features as needed!

