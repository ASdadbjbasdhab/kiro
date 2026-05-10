#!/usr/bin/env python3
"""
Local development setup script for Kiro Account Manager.

This script generates the necessary environment variables and keys
for running the application locally.
"""

import os
import secrets
from cryptography.fernet import Fernet

def generate_local_env():
    """Generate environment variables for local development."""
    
    # Generate a secure secret key for Flask sessions
    secret_key = secrets.token_hex(32)
    
    # Generate encryption key for credential storage
    encryption_key = Fernet.generate_key().decode()
    
    # Create .env file for local development
    env_content = f"""# Kiro Account Manager - Local Development Environment
# Generated automatically by setup_local.py

# Flask Configuration
SECRET_KEY={secret_key}
FLASK_ENV=development
FLASK_DEBUG=True

# Database Configuration
DATABASE_PATH=accounts_local.db

# Encryption Configuration
ENCRYPTION_KEY={encryption_key}

# Server Configuration
PORT=8000
HOST=127.0.0.1

# Security Configuration (for local development)
SESSION_COOKIE_SECURE=False
"""
    
    # Write .env file
    with open('.env', 'w') as f:
        f.write(env_content)
    
    print("✅ Local environment setup complete!")
    print("📁 Created .env file with secure keys")
    print("🔑 Generated SECRET_KEY and ENCRYPTION_KEY")
    print("💾 Database will be created at: accounts_local.db")
    print("\n🚀 You can now run the application with:")
    print("   python run_local.py")

if __name__ == '__main__':
    generate_local_env()