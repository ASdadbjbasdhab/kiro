"""
Generate secure keys for local development.

This script generates:
1. A SECRET_KEY for Flask session management
2. An ENCRYPTION_KEY for Fernet encryption

Usage:
    python generate_keys.py

The script will output environment variable commands that you can copy and paste.
"""

import secrets
from cryptography.fernet import Fernet

def generate_secret_key():
    """Generate a secure random secret key for Flask"""
    return secrets.token_urlsafe(32)

def generate_encryption_key():
    """Generate a Fernet encryption key"""
    return Fernet.generate_key().decode('utf-8')

def main():
    print("=" * 70)
    print("Kiro Account Manager - Key Generation")
    print("=" * 70)
    print()
    print("Generated secure keys for local development:")
    print()
    
    secret_key = generate_secret_key()
    encryption_key = generate_encryption_key()
    
    print("SECRET_KEY:")
    print(f"  {secret_key}")
    print()
    print("ENCRYPTION_KEY:")
    print(f"  {encryption_key}")
    print()
    print("=" * 70)
    print("Copy and paste these commands to set environment variables:")
    print("=" * 70)
    print()
    
    # Windows commands
    print("Windows (Command Prompt):")
    print(f'  set SECRET_KEY={secret_key}')
    print(f'  set ENCRYPTION_KEY={encryption_key}')
    print(f'  set DATABASE_PATH=accounts.db')
    print(f'  set PORT=8000')
    print()
    
    # Windows PowerShell
    print("Windows (PowerShell):")
    print(f'  $env:SECRET_KEY="{secret_key}"')
    print(f'  $env:ENCRYPTION_KEY="{encryption_key}"')
    print(f'  $env:DATABASE_PATH="accounts.db"')
    print(f'  $env:PORT="8000"')
    print()
    
    # Linux/Mac
    print("Linux/Mac (Bash):")
    print(f'  export SECRET_KEY="{secret_key}"')
    print(f'  export ENCRYPTION_KEY="{encryption_key}"')
    print(f'  export DATABASE_PATH="accounts.db"')
    print(f'  export PORT="8000"')
    print()
    
    # .env file
    print("Or create a .env file:")
    print(f'  SECRET_KEY={secret_key}')
    print(f'  ENCRYPTION_KEY={encryption_key}')
    print(f'  DATABASE_PATH=accounts.db')
    print(f'  PORT=8000')
    print()
    
    print("=" * 70)
    print("IMPORTANT SECURITY NOTES:")
    print("=" * 70)
    print("1. Keep these keys secure and never commit them to version control")
    print("2. Use different keys for development and production")
    print("3. If you change ENCRYPTION_KEY, existing encrypted data will be lost")
    print("4. Store production keys securely (e.g., in Render environment variables)")
    print()

if __name__ == '__main__':
    main()
