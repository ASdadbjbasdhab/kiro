#!/usr/bin/env python3
"""
Local development runner for Kiro Account Manager.

This script loads environment variables from .env file and runs the Flask application
in development mode with hot reloading enabled.
"""

import os
import sys
from pathlib import Path

def load_env_file():
    """Load environment variables from .env file."""
    env_file = Path('.env')
    
    if not env_file.exists():
        print("❌ .env file not found!")
        print("🔧 Please run 'python setup_local.py' first to generate environment variables.")
        sys.exit(1)
    
    # Read and parse .env file
    with open(env_file, 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                os.environ[key] = value
    
    print("✅ Loaded environment variables from .env file")

def main():
    """Main function to run the application locally."""
    
    # Load environment variables
    load_env_file()
    
    # Import app after environment is loaded
    from app import create_app
    
    # Create Flask application
    app = create_app()
    
    # Get configuration
    host = os.environ.get('HOST', '127.0.0.1')
    port = int(os.environ.get('PORT', 8000))
    debug = os.environ.get('FLASK_DEBUG', 'True').lower() == 'true'
    
    print(f"\n🚀 Starting Kiro Account Manager...")
    print(f"🌐 Server: http://{host}:{port}")
    print(f"🔧 Debug mode: {'ON' if debug else 'OFF'}")
    print(f"💾 Database: {os.environ.get('DATABASE_PATH', 'accounts_local.db')}")
    print(f"\n📝 Upload JSON files containing Kiro account credentials")
    print(f"🔑 Generate API keys for account connections")
    print(f"⚡ Hot reloading enabled - changes will auto-refresh")
    print(f"\n🛑 Press Ctrl+C to stop the server")
    print("=" * 60)
    
    # Run the application
    try:
        app.run(
            host=host,
            port=port,
            debug=debug,
            use_reloader=debug,
            threaded=True
        )
    except KeyboardInterrupt:
        print(f"\n\n🛑 Server stopped by user")
    except Exception as e:
        print(f"\n❌ Error starting server: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()