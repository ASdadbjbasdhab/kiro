# Kiro Account Manager GUI

A Flask-based web application for managing multiple Kiro accounts. Upload JSON files containing account credentials, view accounts in a list, and activate individual accounts by generating unique API keys for connection management.

## Features

- **Web Interface**: Browser-based interface for account management
- **File Upload**: Upload JSON files with Kiro account credentials
- **Account List**: View all uploaded accounts with status indicators
- **API Key Generation**: Generate secure, unique API keys for each account activation
- **Connection Management**: Activate and deactivate account connections
- **Data Persistence**: Accounts are saved between application restarts
- **Encryption**: Sensitive credentials encrypted at rest using Fernet symmetric encryption

## Technology Stack

- **Web Framework**: Flask 3.0.0
- **WSGI Server**: Gunicorn 21.2.0
- **Database**: SQLite with encrypted credential storage
- **Encryption**: Python `cryptography` library (Fernet)
- **Forms**: Flask-WTF with CSRF protection
- **Testing**: pytest with hypothesis for property-based testing

## Project Structure

```
.
├── app/                    # Flask application package
├── services/               # Business logic layer
│   ├── account_service.py  # Account management and JSON parsing
│   ├── connection_service.py # API key generation and connection management
│   └── encryption_service.py # Encryption/decryption operations
├── storage/                # Data persistence layer
│   └── database.py         # SQLite database operations
├── templates/              # Jinja2 HTML templates
│   ├── base.html           # Base template
│   ├── index.html          # Main page with account list
│   └── error.html          # Error display page
├── static/                 # Static files (CSS, JS, images)
│   └── style.css           # Application styling
├── app.py                  # Application entry point
├── requirements.txt        # Python dependencies
├── render.yaml             # Render deployment configuration
└── README.md               # This file
```

## Setup Instructions

### Prerequisites

- Python 3.11 or higher
- pip (Python package manager)

### Local Development Setup

1. **Clone the repository** (or navigate to the project directory)

2. **Create a virtual environment**:
   ```bash
   python -m venv venv
   ```

3. **Activate the virtual environment**:
   - On Windows:
     ```bash
     venv\Scripts\activate
     ```
   - On macOS/Linux:
     ```bash
     source venv/bin/activate
     ```

4. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

5. **Generate secure keys** (optional, for local development):
   ```bash
   python generate_keys.py
   ```
   This will generate secure SECRET_KEY and ENCRYPTION_KEY values and show you how to set them.

6. **Set environment variables** (optional, defaults will be used if not set):
   ```bash
   # On Windows (PowerShell)
   $env:SECRET_KEY="your-secret-key-here"
   $env:ENCRYPTION_KEY="your-encryption-key-here"
   $env:DATABASE_PATH="accounts.db"
   $env:PORT="8000"

   # On macOS/Linux
   export SECRET_KEY="your-secret-key-here"
   export ENCRYPTION_KEY="your-encryption-key-here"
   export DATABASE_PATH="accounts.db"
   export PORT="8000"
   ```

   **Note**: If `SECRET_KEY` is not set, the application will fail to start. If `ENCRYPTION_KEY` is not set, it will be auto-generated on first run (but existing encrypted data will be unrecoverable after restart).

7. **Run the application**:
   ```bash
   python run.py
   ```

8. **Access the application**:
   Open your browser and navigate to `http://localhost:8000`

### Running Tests

Run the full test suite:
```bash
pytest
```

Run tests with coverage report:
```bash
pytest --cov
```

Run only property-based tests:
```bash
pytest -k "property"
```

Run only unit tests:
```bash
pytest -k "test_" --ignore=tests/integration
```

## Deployment to Render

For detailed deployment instructions, see [DEPLOYMENT.md](DEPLOYMENT.md).

### Quick Start

1. **Push your code to a Git repository** (GitHub, GitLab, or Bitbucket)

2. **Create a new Web Service on Render**:
   - Go to your Render dashboard
   - Click "New +" and select "Blueprint"
   - Connect your Git repository
   - Render will automatically detect the `render.yaml` configuration

3. **Deploy**:
   - Render will automatically build and deploy your application
   - Environment variables (SECRET_KEY, ENCRYPTION_KEY) are auto-generated
   - Access your application at the provided URL

For more details, troubleshooting, and advanced configuration, see [DEPLOYMENT.md](DEPLOYMENT.md).

## Usage

### Uploading Accounts

1. Click the "Choose File" button on the main page
2. Select a JSON file containing Kiro account credentials
3. Click "Upload" to add the account to the list

**Expected JSON format**:
```json
{
  "email": "user@example.com",
  "user_id": "12345",
  "access_token": "your-access-token",
  "refresh_token": "your-refresh-token",
  "plan_name": "Premium",
  "plan_tier": "premium",
  "credits_total": 1000,
  "credits_used": 250,
  "bonus_total": 500,
  "bonus_used": 100,
  "kiro_auth_token_raw": { ... },
  "kiro_profile_raw": { ... },
  "kiro_usage_raw": { ... }
}
```

The file can contain either a single account object or an array of account objects.

### Activating Accounts

1. Find the account in the list
2. Click the "Run" button next to the account
3. A unique API key will be generated and displayed
4. The account status will change to "Active"

### Deactivating Accounts

1. Find the active account in the list
2. Click the "Stop" button next to the account
3. The connection will be terminated and the API key removed
4. The account status will change to "Inactive"

### Deleting Accounts

1. Find the account in the list
2. Click the "Delete" button next to the account
3. The account will be permanently removed from the database

**Warning**: This action cannot be undone.

## Security Considerations

- **Encryption at Rest**: All account credentials (access tokens, refresh tokens) are encrypted using Fernet symmetric encryption before storage
- **API Key Security**: API keys are generated using cryptographically secure random generation (`secrets.token_urlsafe`)
- **CSRF Protection**: All forms include CSRF tokens to prevent cross-site request forgery attacks
- **Input Validation**: File uploads are validated for type and size before processing
- **Secure Sessions**: Session cookies are configured with HTTPOnly and Secure flags in production
- **No Logging of Secrets**: Credentials and API keys are never logged

## Troubleshooting

### Database Errors

If you encounter database errors, the application will display an error message with a recovery option. You can reinitialize the database, but this will result in data loss.

### Encryption Key Issues

If the encryption key changes between restarts, existing encrypted data will be unrecoverable. To prevent this:
- Set the `ENCRYPTION_KEY` environment variable to a persistent value
- On Render, use the auto-generated environment variable (persists across deployments)

### File Upload Errors

- **"Invalid file type"**: Only JSON files are accepted
- **"File too large"**: Maximum file size is 5MB
- **"Invalid JSON syntax"**: Check your JSON file for syntax errors
- **"Missing required fields"**: Ensure your JSON includes all required fields (email, user_id, access_token, refresh_token, plan_name)

## Development

### Running in Development Mode

```bash
# Set Flask environment to development
export FLASK_ENV=development  # macOS/Linux
$env:FLASK_ENV="development"  # Windows PowerShell

# Run with auto-reload
python app.py
```

### Running with Gunicorn (Production Mode)

**Note**: Gunicorn is UNIX-only and will not work on Windows. For Windows development, use the Flask built-in server (`python run.py`).

```bash
# Linux/Mac only
gunicorn --bind 0.0.0.0:8000 --workers 2 --timeout 120 run:app
```

## License

This project is for internal use only.

## Support

For issues or questions, please contact the development team.
"# kiro" 
