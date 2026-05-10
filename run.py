"""
Main entry point for running the Kiro Account Manager Flask application.

This script creates and runs the Flask application using the app factory.
It reads the PORT from environment variables and defaults to 8000.

Usage:
    Development: python run.py
    Production: gunicorn --bind 0.0.0.0:$PORT --workers 2 --timeout 120 run:app

Environment Variables:
    SECRET_KEY: Flask session secret key (required)
    DATABASE_PATH: Path to SQLite database file (default: 'accounts.db')
    ENCRYPTION_KEY: Fernet encryption key for credentials (required)
    PORT: Server port number (default: 8000)
"""

import os
from app import create_app

# Create Flask application instance at module level for gunicorn
app = create_app()

if __name__ == '__main__':
    # Get port from configuration
    port = app.config['PORT']
    
    # Run application in development mode
    app.logger.info(f"Starting Flask application on port {port}")
    app.run(host='0.0.0.0', port=port, debug=False)
