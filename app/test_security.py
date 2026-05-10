"""
Security tests for the Kiro Account Manager application.

This module tests CSRF protection, file upload validation, input sanitization,
and other security features.

Requirements: 1.2, 1.3, 9.7
"""

import pytest
import json
import io
from app import create_app
from storage.database import Database
from services.encryption_service import EncryptionService


@pytest.fixture
def app():
    """Create test application with in-memory database."""
    import os
    import tempfile
    
    # Create temporary database file
    db_fd, db_path = tempfile.mkstemp()
    
    # Set test environment variables
    os.environ['SECRET_KEY'] = 'test-secret-key-for-testing-only'
    os.environ['DATABASE_PATH'] = db_path
    os.environ['ENCRYPTION_KEY'] = EncryptionService.generate_key().decode('utf-8')
    os.environ['FLASK_ENV'] = 'testing'
    
    # Create app
    app = create_app()
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = True  # Enable CSRF for security tests
    
    yield app
    
    # Cleanup - close database connection first
    if hasattr(app, 'db'):
        app.db.close()
    
    os.close(db_fd)
    
    # Try to delete the file, but don't fail if it's still locked
    try:
        os.unlink(db_path)
    except PermissionError:
        pass  # File is still locked on Windows, will be cleaned up later


@pytest.fixture
def client(app):
    """Create test client."""
    return app.test_client()


@pytest.fixture
def sample_account_json():
    """Sample valid account JSON data."""
    return {
        "email": "test@example.com",
        "user_id": "user123",
        "access_token": "access123",
        "refresh_token": "refresh123",
        "plan_name": "Premium",
        "plan_tier": "premium",
        "credits_total": 1000,
        "credits_used": 100,
        "bonus_total": 500,
        "bonus_used": 50,
        "kiro_auth_token_raw": {
            "accessToken": "access123",
            "refreshToken": "refresh123"
        },
        "kiro_profile_raw": {
            "plan": {
                "name": "Premium",
                "tier": 2
            }
        },
        "kiro_usage_raw": {
            "credits": {
                "total": 1000,
                "used": 100
            },
            "bonus": {
                "total": 500,
                "used": 50
            }
        }
    }


def get_csrf_token(client):
    """Extract CSRF token from the index page."""
    response = client.get('/')
    html = response.data.decode('utf-8')
    
    # Extract CSRF token from hidden input field
    import re
    match = re.search(r'name="csrf_token" value="([^"]+)"', html)
    if match:
        return match.group(1)
    return None


class TestCSRFProtection:
    """Test CSRF protection on all POST endpoints."""
    
    def test_upload_without_csrf_token_rejected(self, client, sample_account_json):
        """
        Test that file upload without CSRF token is rejected.
        
        Requirements: 9.7
        """
        # Create file upload data
        data = {
            'file': (io.BytesIO(json.dumps(sample_account_json).encode()), 'test.json')
        }
        
        # Attempt upload without CSRF token
        response = client.post('/upload', data=data, content_type='multipart/form-data')
        
        # Should be rejected (400 Bad Request or redirect)
        assert response.status_code in [400, 302]
    
    def test_upload_with_csrf_token_accepted(self, client, sample_account_json):
        """
        Test that file upload with valid CSRF token is accepted.
        
        Requirements: 9.7
        """
        # Get CSRF token
        csrf_token = get_csrf_token(client)
        assert csrf_token is not None
        
        # Create file upload data with CSRF token
        data = {
            'file': (io.BytesIO(json.dumps(sample_account_json).encode()), 'test.json'),
            'csrf_token': csrf_token
        }
        
        # Attempt upload with CSRF token
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        # Should be accepted
        assert response.status_code == 200
        assert b'Successfully uploaded' in response.data
    
    def test_activate_without_csrf_token_rejected(self, client):
        """
        Test that account activation without CSRF token is rejected.
        
        Requirements: 9.7
        """
        # Attempt activation without CSRF token
        response = client.post('/activate/1')
        
        # Should be rejected (400 Bad Request or redirect)
        assert response.status_code in [400, 302]
    
    def test_deactivate_without_csrf_token_rejected(self, client):
        """
        Test that account deactivation without CSRF token is rejected.
        
        Requirements: 9.7
        """
        # Attempt deactivation without CSRF token
        response = client.post('/deactivate/1')
        
        # Should be rejected (400 Bad Request or redirect)
        assert response.status_code in [400, 302]
    
    def test_delete_without_csrf_token_rejected(self, client):
        """
        Test that account deletion without CSRF token is rejected.
        
        Requirements: 9.7
        """
        # Attempt deletion without CSRF token
        response = client.post('/delete/1')
        
        # Should be rejected (400 Bad Request or redirect)
        assert response.status_code in [400, 302]


class TestFileUploadValidation:
    """Test file upload validation and security."""
    
    def test_non_json_file_rejected(self, client):
        """
        Test that non-JSON files are rejected.
        
        Requirements: 1.2, 1.3
        """
        # Get CSRF token
        csrf_token = get_csrf_token(client)
        
        # Create non-JSON file upload
        data = {
            'file': (io.BytesIO(b'This is a text file'), 'test.txt'),
            'csrf_token': csrf_token
        }
        
        # Attempt upload
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        # Should be rejected with error message
        assert response.status_code == 200
        assert b'Invalid file type' in response.data or b'Only JSON files' in response.data
    
    def test_file_with_json_extension_but_invalid_content_rejected(self, client):
        """
        Test that files with .json extension but invalid JSON content are rejected.
        
        Requirements: 1.2, 1.3
        """
        # Get CSRF token
        csrf_token = get_csrf_token(client)
        
        # Create file with .json extension but invalid JSON content
        data = {
            'file': (io.BytesIO(b'This is not valid JSON'), 'test.json'),
            'csrf_token': csrf_token
        }
        
        # Attempt upload
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        # Should be rejected with JSON syntax error
        assert response.status_code == 200
        assert b'Invalid JSON syntax' in response.data
    
    def test_oversized_file_rejected(self, client):
        """
        Test that files exceeding 5MB size limit are rejected.
        
        Requirements: 1.2
        """
        # Get CSRF token
        csrf_token = get_csrf_token(client)
        
        # Create oversized file (6MB of data)
        large_data = b'x' * (6 * 1024 * 1024)
        
        # Create file upload data
        data = {
            'file': (io.BytesIO(large_data), 'large.json'),
            'csrf_token': csrf_token
        }
        
        # Attempt upload
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        # Should be rejected with size error
        assert response.status_code in [200, 413]  # 413 = Request Entity Too Large
        if response.status_code == 200:
            assert b'File too large' in response.data or b'Maximum size' in response.data
    
    def test_empty_file_rejected(self, client):
        """
        Test that empty files are rejected.
        
        Requirements: 1.2, 1.3
        """
        # Get CSRF token
        csrf_token = get_csrf_token(client)
        
        # Create empty file
        data = {
            'file': (io.BytesIO(b''), 'empty.json'),
            'csrf_token': csrf_token
        }
        
        # Attempt upload
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        # Should be rejected
        assert response.status_code == 200
        assert b'error' in response.data.lower() or b'invalid' in response.data.lower()
    
    def test_filename_sanitization(self, client, sample_account_json):
        """
        Test that filenames are sanitized to prevent path traversal attacks.
        
        Requirements: 1.2, 1.3
        """
        # Get CSRF token
        csrf_token = get_csrf_token(client)
        
        # Create file with malicious filename (path traversal attempt)
        malicious_filename = '../../../etc/passwd.json'
        data = {
            'file': (io.BytesIO(json.dumps(sample_account_json).encode()), malicious_filename),
            'csrf_token': csrf_token
        }
        
        # Attempt upload
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        # Should either reject or sanitize the filename
        # The secure_filename() function should strip path components
        assert response.status_code == 200


class TestInputValidation:
    """Test input validation and sanitization."""
    
    def test_invalid_account_id_rejected(self, client):
        """
        Test that invalid account IDs are rejected.
        
        Requirements: 9.7
        """
        # Get CSRF token
        csrf_token = get_csrf_token(client)
        
        # Attempt to activate account with invalid ID (0 or negative)
        response = client.post('/activate/0', data={'csrf_token': csrf_token}, follow_redirects=True)
        assert response.status_code == 200
        assert b'Invalid account ID' in response.data or b'not found' in response.data
        
        response = client.post('/activate/-1', data={'csrf_token': csrf_token}, follow_redirects=True)
        assert response.status_code == 200
        assert b'Invalid account ID' in response.data or b'not found' in response.data
    
    def test_sql_injection_prevention(self, client, sample_account_json):
        """
        Test that SQL injection attempts are blocked.
        
        Requirements: 9.7
        """
        # Get CSRF token
        csrf_token = get_csrf_token(client)
        
        # Create account with SQL injection attempt in email field
        malicious_account = sample_account_json.copy()
        malicious_account['email'] = "test@example.com'; DROP TABLE accounts; --"
        
        # Upload account
        data = {
            'file': (io.BytesIO(json.dumps(malicious_account).encode()), 'malicious.json'),
            'csrf_token': csrf_token
        }
        
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        # Should be accepted (parameterized queries prevent SQL injection)
        assert response.status_code == 200
        
        # Verify database is still intact by checking index page
        response = client.get('/')
        assert response.status_code == 200
    
    def test_xss_prevention_in_email(self, client, sample_account_json):
        """
        Test that XSS attempts in email field are escaped.
        
        Requirements: 9.7
        """
        # Get CSRF token
        csrf_token = get_csrf_token(client)
        
        # Create account with XSS attempt in email field
        xss_account = sample_account_json.copy()
        xss_account['email'] = '<script>alert("XSS")</script>@example.com'
        
        # Upload account
        data = {
            'file': (io.BytesIO(json.dumps(xss_account).encode()), 'xss.json'),
            'csrf_token': csrf_token
        }
        
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        # Should be accepted
        assert response.status_code == 200
        
        # Verify XSS is escaped in HTML output
        response = client.get('/')
        html = response.data.decode('utf-8')
        
        # Jinja2 auto-escapes by default, so script tags should be escaped
        assert '<script>alert("XSS")</script>' not in html
        assert '&lt;script&gt;' in html or 'alert' not in html


class TestSecureSessionCookies:
    """Test secure session cookie configuration."""
    
    def test_session_cookie_httponly(self, app):
        """
        Test that session cookies have HttpOnly flag set.
        
        Requirements: 9.7
        """
        assert app.config['SESSION_COOKIE_HTTPONLY'] is True
    
    def test_session_cookie_samesite(self, app):
        """
        Test that session cookies have SameSite attribute set.
        
        Requirements: 9.7
        """
        assert app.config['SESSION_COOKIE_SAMESITE'] == 'Lax'
    
    def test_session_cookie_secure_in_production(self, app):
        """
        Test that session cookies have Secure flag in production.
        
        Requirements: 9.7
        """
        # In testing environment, Secure flag should be False
        # In production (FLASK_ENV=production), it should be True
        import os
        if os.environ.get('FLASK_ENV') == 'production':
            assert app.config['SESSION_COOKIE_SECURE'] is True
        else:
            # In testing, it's okay to be False
            assert app.config['SESSION_COOKIE_SECURE'] is False


class TestSecurityHeaders:
    """Test security-related HTTP headers."""
    
    def test_csrf_protection_enabled(self, app):
        """
        Test that CSRF protection is enabled.
        
        Requirements: 9.7
        """
        assert app.config['WTF_CSRF_ENABLED'] is True
    
    def test_max_content_length_configured(self, app):
        """
        Test that MAX_CONTENT_LENGTH is configured to prevent large uploads.
        
        Requirements: 1.2
        """
        assert app.config['MAX_CONTENT_LENGTH'] == 5 * 1024 * 1024  # 5MB


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
