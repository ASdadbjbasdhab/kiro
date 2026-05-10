"""
Flask application factory for Kiro Account Manager.

This module provides the create_app() factory function for initializing
the Flask application with proper configuration, database setup, and
service initialization.
"""

import os
import logging
import time
from flask import Flask, request, g
from flask_wtf.csrf import CSRFProtect
from storage.database import Database
from services.encryption_service import EncryptionService
from services.account_service import AccountService
from services.connection_service import ConnectionService


def create_app():
    """
    Create and configure Flask application instance.
    
    Initializes the Flask application with configuration from environment
    variables, sets up database schema, initializes services, and configures
    logging.
    
    Environment Variables:
        SECRET_KEY: Flask session secret key (required)
        DATABASE_PATH: Path to SQLite database file (default: 'accounts.db')
        ENCRYPTION_KEY: Fernet encryption key for credentials (auto-generated if not present)
        PORT: Server port number (default: 8000)
    
    Returns:
        Configured Flask application instance
    
    Raises:
        ValueError: If required environment variables are missing
    
    Requirements: 6.7, 8.3, 8.4, 8.6, 9.1, 10.5
    
    Example:
        >>> app = create_app()
        >>> app.run(host='0.0.0.0', port=8000)
    """
    # Create Flask application
    app = Flask(__name__)
    
    # Configure logging first so we can log configuration issues (Requirements 6.6, 6.7, 8.7)
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Log application startup (Requirements 6.7, 8.7)
    app.logger.info("=" * 60)
    app.logger.info("Kiro Account Manager - Application Starting")
    app.logger.info("=" * 60)
    
    # Load configuration from environment variables
    secret_key = os.environ.get('SECRET_KEY')
    if not secret_key:
        raise ValueError("SECRET_KEY environment variable is required")
    
    # Handle encryption key - generate if not present (Requirements 10.5)
    encryption_key = os.environ.get('ENCRYPTION_KEY')
    database_path = os.environ.get('DATABASE_PATH', 'accounts.db')
    
    if not encryption_key:
        # Check if database already exists - if so, warn about data loss
        if os.path.exists(database_path):
            app.logger.warning(
                "ENCRYPTION_KEY not found but database exists. "
                "Generating new encryption key. "
                "WARNING: Existing encrypted data will be unrecoverable. "
                "To preserve existing data, set ENCRYPTION_KEY environment variable."
            )
        
        # Generate new encryption key
        encryption_key_bytes = EncryptionService.generate_key()
        encryption_key = encryption_key_bytes.decode('utf-8')
        
        app.logger.info(
            "Generated new ENCRYPTION_KEY. "
            "Store this key securely to access encrypted data: %s",
            encryption_key
        )
        app.logger.warning(
            "IMPORTANT: Set ENCRYPTION_KEY environment variable to persist this key. "
            "Without it, encrypted data cannot be recovered after restart."
        )
    
    app.config['SECRET_KEY'] = secret_key
    app.config['DATABASE_PATH'] = database_path
    app.config['ENCRYPTION_KEY'] = encryption_key.encode() if isinstance(encryption_key, str) else encryption_key
    app.config['PORT'] = int(os.environ.get('PORT', 8000))
    
    # Set MAX_CONTENT_LENGTH to 5MB for file uploads (Requirements 1.2)
    app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB
    
    # Configure CSRF protection (Requirements 9.7)
    app.config['WTF_CSRF_ENABLED'] = True
    app.config['WTF_CSRF_TIME_LIMIT'] = None  # No time limit for CSRF tokens
    csrf = CSRFProtect(app)
    app.logger.info("CSRF protection enabled")
    
    # Configure secure session cookies (Requirements 9.7)
    app.config['SESSION_COOKIE_HTTPONLY'] = True  # Prevent JavaScript access to session cookie
    app.config['SESSION_COOKIE_SECURE'] = os.environ.get('FLASK_ENV') == 'production'  # HTTPS only in production
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'  # CSRF protection
    app.logger.info("Secure session cookies configured")
    
    # Initialize database and create schema if not exists (Requirements 2.6, 10.6)
    try:
        db = Database(app.config['DATABASE_PATH'])
        db.initialize_schema()
        app.logger.info(f"Database initialized at {app.config['DATABASE_PATH']}")
    except Exception as e:
        # Graceful degradation for corrupted database (Requirements 10.6)
        app.logger.error(f"Failed to initialize database: {e}", exc_info=True)
        
        # Check if database file exists and might be corrupted
        if os.path.exists(app.config['DATABASE_PATH']) and app.config['DATABASE_PATH'] != ':memory:':
            app.logger.error(
                f"Database file exists but initialization failed. "
                f"The database at {app.config['DATABASE_PATH']} may be corrupted. "
                f"To recover, you can delete the database file and restart the application. "
                f"WARNING: This will result in data loss - all accounts will be removed."
            )
            raise RuntimeError(
                f"Database initialization failed. The database may be corrupted. "
                f"Error details: {str(e)}. "
                f"To recover, delete the database file at {app.config['DATABASE_PATH']} and restart. "
                f"WARNING: This will delete all stored accounts."
            )
        else:
            # Database doesn't exist or is in-memory, re-raise original error
            raise
    
    # Initialize EncryptionService
    try:
        encryption_service = EncryptionService(app.config['ENCRYPTION_KEY'])
        app.logger.info("Encryption service initialized")
    except Exception as e:
        app.logger.error(f"Failed to initialize encryption service: {e}")
        raise
    
    # Initialize AccountService
    try:
        account_service = AccountService(db, encryption_service)
        app.logger.info("Account service initialized")
    except Exception as e:
        app.logger.error(f"Failed to initialize account service: {e}")
        raise
    
    # Initialize ConnectionService
    try:
        connection_service = ConnectionService(db)
        app.logger.info("Connection service initialized")
    except Exception as e:
        app.logger.error(f"Failed to initialize connection service: {e}")
        raise
    
    # Store services in app context for access in routes
    app.db = db
    app.encryption_service = encryption_service
    app.account_service = account_service
    app.connection_service = connection_service
    
    # Register routes
    from app.routes import register_routes
    register_routes(app)
    app.logger.info("Routes registered")
    
    # Register error handlers (Requirements 6.6, 9.4, 10.6)
    register_error_handlers(app)
    app.logger.info("Error handlers registered")
    
    # Register request logging middleware (Requirements 6.6)
    register_request_logging(app)
    app.logger.info("Request logging middleware registered")
    
    # Log application startup and readiness status (Requirements 8.7)
    app.logger.info(f"Application initialized successfully on port {app.config['PORT']}")
    app.logger.info("Application is ready to accept requests")
    app.logger.info("=" * 60)
    
    return app


def register_error_handlers(app):
    """
    Register error handlers for HTTP errors and application errors.
    
    Handles 400 Bad Request, 404 Not Found, and 500 Internal Server Error
    with appropriate user messages and logging.
    
    Args:
        app: Flask application instance
    
    Requirements: 6.6, 9.4, 10.6
    """
    from flask import flash, redirect, url_for
    
    @app.errorhandler(400)
    def bad_request(error):
        """
        Handle 400 Bad Request errors.
        
        Displays error message using Flask flash() and redirects to index page.
        
        Args:
            error: The error object containing error details
        
        Returns:
            Redirect to index page with error message
        
        Requirements: 6.6, 9.4
        """
        error_message = str(error.description) if hasattr(error, 'description') else 'Bad request'
        flash(f'Invalid request: {error_message}', 'error')
        app.logger.warning(f'400 Bad Request: {error_message}')
        return redirect(url_for('index'))
    
    @app.errorhandler(404)
    def not_found(error):
        """
        Handle 404 Not Found errors.
        
        Displays "Account not found" message and redirects to index page.
        
        Args:
            error: The error object containing error details
        
        Returns:
            Redirect to index page with error message
        
        Requirements: 6.6, 9.4
        """
        flash('Account not found', 'error')
        app.logger.warning(f'404 Not Found: {error}')
        return redirect(url_for('index'))
    
    @app.errorhandler(500)
    def internal_error(error):
        """
        Handle 500 Internal Server Error.
        
        Logs full stack trace with app.logger.error() and displays generic
        error message to user without exposing stack trace details.
        
        Args:
            error: The error object containing error details
        
        Returns:
            Redirect to index page with generic error message
        
        Requirements: 6.6, 9.4, 10.6
        """
        # Log full stack trace for debugging (Requirements 10.6)
        app.logger.error(f'500 Internal Server Error: {error}', exc_info=True)
        
        # Display generic error message to user (do not expose stack trace)
        flash('An internal error occurred. Please try again later.', 'error')
        return redirect(url_for('index'))


def register_request_logging(app):
    """
    Register request logging middleware for HTTP request monitoring.
    
    Logs all HTTP requests with method, path, status code, and response time.
    Also logs failed authentication attempts and validation errors.
    
    Args:
        app: Flask application instance
    
    Requirements: 6.6
    """
    
    @app.before_request
    def before_request():
        """
        Record request start time before processing.
        
        Stores the start time in Flask's g object for calculating response time.
        """
        g.start_time = time.time()
    
    @app.after_request
    def after_request(response):
        """
        Log request details after processing.
        
        Logs HTTP method, path, status code, and response time for all requests.
        Does not log sensitive data like credentials or API keys.
        
        Args:
            response: Flask response object
        
        Returns:
            Unmodified response object
        
        Requirements: 6.6
        """
        # Calculate response time
        if hasattr(g, 'start_time'):
            response_time = (time.time() - g.start_time) * 1000  # Convert to milliseconds
        else:
            response_time = 0
        
        # Get request details (do not log sensitive data)
        method = request.method
        path = request.path
        status_code = response.status_code
        
        # Log request with appropriate level based on status code
        if status_code >= 500:
            app.logger.error(
                f"Request: {method} {path} - Status: {status_code} - "
                f"Response Time: {response_time:.2f}ms"
            )
        elif status_code >= 400:
            app.logger.warning(
                f"Request: {method} {path} - Status: {status_code} - "
                f"Response Time: {response_time:.2f}ms"
            )
        else:
            app.logger.info(
                f"Request: {method} {path} - Status: {status_code} - "
                f"Response Time: {response_time:.2f}ms"
            )
        
        return response
