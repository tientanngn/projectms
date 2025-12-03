from flask import Flask, send_from_directory, request
from flask_login import LoginManager
from flask_cors import CORS
from models import db, User
from config import config
from auth import auth_bp
from routes import tasks_bp, projects_bp, notifications_bp
from socketio_handlers import socketio
import os

def create_app(config_name=None):
    """Application factory pattern"""
    app = Flask(__name__, static_folder='../frontend', static_url_path='')
    
    # Load configuration
    config_name = config_name or os.environ.get('FLASK_ENV', 'development')
    app.config.from_object(config[config_name])
    
    # Initialize extensions
    db.init_app(app)
    # Configure CORS - allow all origins for development, Flask-CORS will handle headers
    CORS(app, 
         resources={r"/api/*": {"origins": "*", "supports_credentials": True}},
         supports_credentials=True)
    
    # Initialize Flask-Login
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = None  # Disable automatic redirect to avoid CORS issues
    login_manager.session_protection = "strong"
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    # Custom unauthorized handler that returns JSON instead of redirecting
    @login_manager.unauthorized_handler
    def unauthorized():
        from flask import jsonify
        return jsonify({'error': 'Unauthorized - please login'}), 401
    
    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(tasks_bp)
    app.register_blueprint(projects_bp)
    app.register_blueprint(notifications_bp)
    from routes import activity_bp
    app.register_blueprint(activity_bp)
    
    # Initialize SocketIO
    socketio.init_app(app, cors_allowed_origins="*")
    
    # Global error handler to log errors (CORS is handled by Flask-CORS)
    @app.errorhandler(Exception)
    def handle_error(e):
        from flask import jsonify
        import traceback
        print(f"Error: {str(e)}")
        if app.debug:
            print(traceback.format_exc())
        # Flask-CORS will automatically add headers
        return jsonify({'error': str(e)}), 500
    
    # Create database tables
    with app.app_context():
        db.create_all()
    
    # Serve frontend files
    @app.route('/')
    def index():
        return send_from_directory(app.static_folder, 'index.html')
    
    # Handle favicon.ico gracefully
    @app.route('/favicon.ico')
    def favicon():
        from flask import abort
        # Return 204 No Content instead of 404 to avoid errors
        return '', 204
    
    @app.route('/<path:path>')
    def serve_static(path):
        # Skip favicon.ico (already handled above)
        if path == 'favicon.ico':
            return '', 204
        try:
            return send_from_directory(app.static_folder, path)
        except Exception as e:
            # If file not found, return 404 gracefully
            from flask import abort
            abort(404)
    
    return app

# Create app instance
app = create_app()

if __name__ == '__main__':
    # Run with SocketIO support
    # Use allow_unsafe_werkzeug=True for development only
    socketio.run(app, host='0.0.0.0', port=5000, debug=True, allow_unsafe_werkzeug=True)

