# Flask Application Factory

This module implements the Flask application factory pattern for the Kiro Account Manager.

## Overview

The `create_app()` function initializes and configures the Flask application with:
- Configuration from environment variables
- Database initialization with schema creation
- Service layer initialization (Encryption, Account, Connection)
- Logging configuration with timestamps

## Usage

```python
from app import create_app

# Create Flask application
app = create_app()

# Run the application
app.run(host='0.0.0.0', port=8000)
```

Or use the provided `run.py` script:

```bash
python run.py
```

## Environment Variables

The following environment variables are required:

- **SECRET_KEY**: Flask session secret key (required)
- **ENCRYPTION_KEY**: Fernet encryption key for credentials (required)
- **DATABASE_PATH**: Path to SQLite database file (default: 'accounts.db')
- **PORT**: Server port number (default: 8000)

### Example Setup

```bash
# Generate encryption key
python -c "from services.encryption_service import EncryptionService; print(EncryptionService.generate_key().decode())"

# Set environment variables
export SECRET_KEY="your-secret-key-here"
export ENCRYPTION_KEY="your-encryption-key-here"
export DATABASE_PATH="accounts.db"
export PORT="8000"

# Run application
python run.py
```

## Configuration

The app factory sets the following Flask configuration:

- **MAX_CONTENT_LENGTH**: 5MB (for file uploads, per Requirements 1.2)
- **SECRET_KEY**: From environment variable
- **DATABASE_PATH**: From environment variable or default 'accounts.db'
- **ENCRYPTION_KEY**: From environment variable
- **PORT**: From environment variable or default 8000

## Services

The following services are initialized and attached to the app instance:

- **app.db**: Database instance with initialized schema
- **app.encryption_service**: EncryptionService for credential encryption
- **app.account_service**: AccountService for account management
- **app.connection_service**: ConnectionService for API key management

## Logging

The application uses Python's standard logging with:
- Log level: INFO
- Format: `%(asctime)s - %(name)s - %(levelname)s - %(message)s`
- Timestamp format: `%Y-%m-%d %H:%M:%S`

## Testing

Run the test suite:

```bash
python -m pytest app/test_app_factory.py -v
```

## Requirements Satisfied

- **6.7**: Connection Manager handles server startup gracefully
- **8.3**: Connection Manager binds to PORT environment variable
- **8.4**: Defaults to port 8000 when PORT not set
- **8.6**: Handles environment-specific configuration through environment variables
- **9.1**: Implements web application using Flask
- **Requirements 1.2**: Sets MAX_CONTENT_LENGTH to 5MB for file uploads
- **Requirements 2.6**: Initializes database and creates schema if not exists
