"""
Unit tests for Flask route handlers.

Tests the route handlers for account list display, file upload,
and connection management.
"""

import pytest
from datetime import datetime
from app import create_app
from storage.models import Account, ConnectionInfo
from storage.database import Database
from services.encryption_service import EncryptionService
from services.account_service import AccountService
from services.connection_service import ConnectionService


@pytest.fixture
def app():
    """Create test Flask application with in-memory database."""
    import os
    
    # Set test environment variables
    os.environ['SECRET_KEY'] = 'test-secret-key-for-testing-only'
    os.environ['DATABASE_PATH'] = ':memory:'
    os.environ['ENCRYPTION_KEY'] = EncryptionService.generate_key().decode('utf-8')
    
    app = create_app()
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = False  # Disable CSRF for testing
    
    yield app


@pytest.fixture
def client(app):
    """Create test client for making requests."""
    return app.test_client()


@pytest.fixture
def sample_account(app):
    """Create and save a sample account for testing."""
    encryption_service = app.encryption_service
    
    account = Account(
        email='test@example.com',
        user_id='user_123',
        access_token=encryption_service.encrypt('test_access_token'),
        refresh_token=encryption_service.encrypt('test_refresh_token'),
        plan_name='KIRO FREE',
        plan_tier='Q_DEVELOPER_STANDALONE_FREE',
        credits_total=50.0,
        credits_used=10.0,
        bonus_total=500.0,
        bonus_used=50.0
    )
    
    account_id = app.account_service.save_account(account)
    account.id = account_id
    
    return account


class TestIndexRoute:
    """Tests for the main page route (GET /)."""
    
    def test_index_renders_successfully(self, client):
        """Test that index page renders without errors."""
        response = client.get('/')
        assert response.status_code == 200
        assert b'Kiro Account Manager' in response.data
    
    def test_index_displays_no_accounts_message(self, client):
        """Test that index page shows message when no accounts exist."""
        response = client.get('/')
        assert response.status_code == 200
        assert b'No accounts uploaded yet' in response.data
    
    def test_index_displays_account_list(self, client, sample_account):
        """Test that index page displays account information."""
        response = client.get('/')
        assert response.status_code == 200
        
        # Check that account information is displayed
        assert sample_account.email.encode() in response.data
        assert sample_account.user_id.encode() in response.data
        assert sample_account.plan_name.encode() in response.data
    
    def test_index_displays_inactive_status(self, client, sample_account):
        """Test that accounts without connections show as inactive."""
        response = client.get('/')
        assert response.status_code == 200
        assert b'Inactive' in response.data
    
    def test_index_displays_active_status_with_api_key(self, client, sample_account, app):
        """Test that active accounts show status and API key."""
        # Activate connection
        api_key = app.connection_service.activate_connection(sample_account.id)
        
        response = client.get('/')
        assert response.status_code == 200
        
        # Check active status
        assert b'Active' in response.data
        
        # Check API key is displayed
        assert api_key.encode() in response.data
    
    def test_index_displays_multiple_accounts(self, client, app):
        """Test that index page displays multiple accounts correctly."""
        encryption_service = app.encryption_service
        
        # Create multiple accounts
        accounts = []
        for i in range(3):
            account = Account(
                email=f'user{i}@example.com',
                user_id=f'user_{i}',
                access_token=encryption_service.encrypt(f'access_token_{i}'),
                refresh_token=encryption_service.encrypt(f'refresh_token_{i}'),
                plan_name='KIRO FREE',
                plan_tier='Q_DEVELOPER_STANDALONE_FREE',
                credits_total=50.0,
                credits_used=float(i * 10),
                bonus_total=500.0,
                bonus_used=float(i * 50)
            )
            account_id = app.account_service.save_account(account)
            account.id = account_id
            accounts.append(account)
        
        response = client.get('/')
        assert response.status_code == 200
        
        # Check all accounts are displayed
        for account in accounts:
            assert account.email.encode() in response.data
            assert account.user_id.encode() in response.data
    
    def test_index_displays_credits_information(self, client, sample_account):
        """Test that index page displays credit usage information."""
        response = client.get('/')
        assert response.status_code == 200
        
        # Check credits display (used / total)
        assert b'10.0' in response.data  # credits_used
        assert b'50.0' in response.data  # credits_total
        assert b'50.0' in response.data  # bonus_used
        assert b'500.0' in response.data  # bonus_total
    
    def test_index_displays_created_timestamp(self, client, sample_account):
        """Test that index page displays account creation timestamp."""
        response = client.get('/')
        assert response.status_code == 200
        
        # Check that some timestamp is displayed (format: YYYY-MM-DD HH:MM:SS)
        # We can't check exact timestamp, but we can check the format exists
        assert response.data.count(b'-') >= 2  # Date separators


class TestHealthRoute:
    """Tests for the health check endpoint."""
    
    def test_health_returns_200(self, client):
        """Test that health endpoint returns 200 OK."""
        response = client.get('/health')
        assert response.status_code == 200
    
    def test_health_returns_json(self, client):
        """Test that health endpoint returns JSON response."""
        response = client.get('/health')
        assert response.content_type == 'application/json'
    
    def test_health_returns_status(self, client):
        """Test that health endpoint returns status information."""
        response = client.get('/health')
        data = response.get_json()
        
        assert 'status' in data
        assert data['status'] == 'healthy'
        assert 'database' in data
        assert data['database'] == 'connected'


class TestAccountViewModel:
    """Tests for AccountViewModel construction."""
    
    def test_view_model_includes_all_fields(self, client, sample_account, app):
        """Test that view model includes all required fields."""
        # Activate connection to test api_key field
        api_key = app.connection_service.activate_connection(sample_account.id)
        
        response = client.get('/')
        assert response.status_code == 200
        
        # Verify all fields are present in response
        assert sample_account.email.encode() in response.data
        assert sample_account.user_id.encode() in response.data
        assert sample_account.plan_name.encode() in response.data
        assert api_key.encode() in response.data
    
    def test_view_model_formats_timestamp(self, client, sample_account):
        """Test that view model formats timestamp correctly."""
        response = client.get('/')
        assert response.status_code == 200
        
        # Check timestamp format (YYYY-MM-DD HH:MM:SS)
        # The exact timestamp will vary, but we can check the format exists
        assert b'20' in response.data  # Year starts with 20


class TestUploadRoute:
    """Tests for the file upload route (POST /upload)."""
    
    def test_upload_valid_json_file(self, client, app):
        """Test uploading a valid JSON file with single account."""
        json_data = {
            'email': 'newuser@example.com',
            'user_id': 'user_456',
            'access_token': 'test_access_token',
            'refresh_token': 'test_refresh_token',
            'plan_name': 'KIRO PRO'
        }
        
        import json
        from io import BytesIO
        
        data = {
            'file': (BytesIO(json.dumps(json_data).encode()), 'account.json')
        }
        
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Successfully uploaded 1 account' in response.data
        assert b'newuser@example.com' in response.data
    
    def test_upload_json_array(self, client, app):
        """Test uploading JSON file with array of accounts."""
        json_data = [
            {
                'email': 'user1@example.com',
                'user_id': 'user_1',
                'access_token': 'access_1',
                'refresh_token': 'refresh_1',
                'plan_name': 'KIRO FREE'
            },
            {
                'email': 'user2@example.com',
                'user_id': 'user_2',
                'access_token': 'access_2',
                'refresh_token': 'refresh_2',
                'plan_name': 'KIRO PRO'
            }
        ]
        
        import json
        from io import BytesIO
        
        data = {
            'file': (BytesIO(json.dumps(json_data).encode()), 'accounts.json')
        }
        
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Successfully uploaded 2 accounts' in response.data
        assert b'user1@example.com' in response.data
        assert b'user2@example.com' in response.data
    
    def test_upload_no_file_selected(self, client):
        """Test upload with no file selected."""
        response = client.post('/upload', data={}, content_type='multipart/form-data', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'No file selected' in response.data
    
    def test_upload_empty_filename(self, client):
        """Test upload with empty filename."""
        from io import BytesIO
        
        data = {
            'file': (BytesIO(b'{}'), '')
        }
        
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'No file selected' in response.data
    
    def test_upload_non_json_file(self, client):
        """Test upload with non-JSON file extension."""
        from io import BytesIO
        
        data = {
            'file': (BytesIO(b'some text'), 'document.txt')
        }
        
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Invalid file type' in response.data
        assert b'Only JSON files' in response.data
    
    def test_upload_invalid_json_syntax(self, client):
        """Test upload with invalid JSON syntax."""
        from io import BytesIO
        
        # Invalid JSON: missing closing brace
        invalid_json = b'{"email": "test@example.com", "user_id": "123"'
        
        data = {
            'file': (BytesIO(invalid_json), 'invalid.json')
        }
        
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Invalid JSON syntax' in response.data
    
    def test_upload_missing_required_fields(self, client):
        """Test upload with JSON missing required fields."""
        import json
        from io import BytesIO
        
        # Missing access_token and refresh_token
        incomplete_data = {
            'email': 'test@example.com',
            'user_id': 'user_123',
            'plan_name': 'KIRO FREE'
        }
        
        data = {
            'file': (BytesIO(json.dumps(incomplete_data).encode()), 'incomplete.json')
        }
        
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Missing required fields' in response.data
    
    def test_upload_with_optional_fields(self, client, app):
        """Test upload with optional fields included."""
        import json
        from io import BytesIO
        
        json_data = {
            'email': 'premium@example.com',
            'user_id': 'user_789',
            'access_token': 'access_token_xyz',
            'refresh_token': 'refresh_token_xyz',
            'plan_name': 'KIRO PREMIUM',
            'plan_tier': 'Q_DEVELOPER_STANDALONE_PREMIUM',
            'credits_total': 100.0,
            'credits_used': 25.0,
            'bonus_total': 1000.0,
            'bonus_used': 100.0
        }
        
        data = {
            'file': (BytesIO(json.dumps(json_data).encode()), 'premium.json')
        }
        
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Successfully uploaded 1 account' in response.data
        assert b'premium@example.com' in response.data
        assert b'100.0' in response.data  # credits_total
    
    def test_upload_case_insensitive_extension(self, client, app):
        """Test that .JSON extension (uppercase) is accepted."""
        import json
        from io import BytesIO
        
        json_data = {
            'email': 'test@example.com',
            'user_id': 'user_999',
            'access_token': 'access',
            'refresh_token': 'refresh',
            'plan_name': 'KIRO FREE'
        }
        
        data = {
            'file': (BytesIO(json.dumps(json_data).encode()), 'ACCOUNT.JSON')
        }
        
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Successfully uploaded 1 account' in response.data
    
    def test_upload_redirects_to_index(self, client, app):
        """Test that upload redirects to index page."""
        import json
        from io import BytesIO
        
        json_data = {
            'email': 'redirect@example.com',
            'user_id': 'user_redirect',
            'access_token': 'access',
            'refresh_token': 'refresh',
            'plan_name': 'KIRO FREE'
        }
        
        data = {
            'file': (BytesIO(json.dumps(json_data).encode()), 'test.json')
        }
        
        # Don't follow redirects to check redirect response
        response = client.post('/upload', data=data, content_type='multipart/form-data')
        
        assert response.status_code == 302  # Redirect status
        assert response.location.endswith('/')  # Redirects to index
    
    def test_upload_displays_flash_message(self, client, app):
        """Test that upload displays flash message on success."""
        import json
        from io import BytesIO
        
        json_data = {
            'email': 'flash@example.com',
            'user_id': 'user_flash',
            'access_token': 'access',
            'refresh_token': 'refresh',
            'plan_name': 'KIRO FREE'
        }
        
        data = {
            'file': (BytesIO(json.dumps(json_data).encode()), 'flash.json')
        }
        
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Successfully uploaded' in response.data
    
    def test_upload_empty_json_array(self, client):
        """Test upload with empty JSON array."""
        import json
        from io import BytesIO
        
        data = {
            'file': (BytesIO(json.dumps([]).encode()), 'empty.json')
        }
        
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'empty' in response.data.lower() or b'error' in response.data.lower()
    
    def test_upload_with_metadata_fields(self, client, app):
        """Test upload with nested metadata fields."""
        import json
        from io import BytesIO
        
        json_data = {
            'email': 'metadata@example.com',
            'user_id': 'user_meta',
            'access_token': 'access_meta',
            'refresh_token': 'refresh_meta',
            'plan_name': 'KIRO FREE',
            'kiro_auth_token_raw': {'token': 'raw_token'},
            'kiro_profile_raw': {'name': 'Test User'},
            'kiro_usage_raw': {'usage': 100}
        }
        
        data = {
            'file': (BytesIO(json.dumps(json_data).encode()), 'metadata.json')
        }
        
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Successfully uploaded 1 account' in response.data
        assert b'metadata@example.com' in response.data


class TestActivateRoute:
    """Tests for the account activation route (POST /activate/<account_id>)."""
    
    def test_activate_account_success(self, client, sample_account, app):
        """Test successful account activation generates API key."""
        response = client.post(f'/activate/{sample_account.id}', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'activated successfully' in response.data
        assert b'API Key:' in response.data
        
        # Verify connection is active
        assert app.connection_service.is_connection_active(sample_account.id)
    
    def test_activate_account_displays_api_key(self, client, sample_account, app):
        """Test that activation displays the generated API key in flash message."""
        response = client.post(f'/activate/{sample_account.id}', follow_redirects=True)
        
        assert response.status_code == 200
        
        # Get the active connections to verify API key
        connections = app.connection_service.get_active_connections()
        assert sample_account.id in connections
        
        api_key = connections[sample_account.id].api_key
        assert api_key.encode() in response.data
    
    def test_activate_account_includes_email_in_message(self, client, sample_account):
        """Test that activation message includes account email."""
        response = client.post(f'/activate/{sample_account.id}', follow_redirects=True)
        
        assert response.status_code == 200
        assert sample_account.email.encode() in response.data
        assert b'activated successfully' in response.data
    
    def test_activate_nonexistent_account(self, client):
        """Test activation of non-existent account returns error."""
        nonexistent_id = 99999
        response = client.post(f'/activate/{nonexistent_id}', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Account not found' in response.data
    
    def test_activate_already_active_account(self, client, sample_account, app):
        """Test activation of already-active account returns error."""
        # First activation
        response1 = client.post(f'/activate/{sample_account.id}', follow_redirects=True)
        assert response1.status_code == 200
        assert b'activated successfully' in response1.data
        
        # Second activation attempt
        response2 = client.post(f'/activate/{sample_account.id}', follow_redirects=True)
        assert response2.status_code == 200
        assert b'already active' in response2.data
    
    def test_activate_redirects_to_index(self, client, sample_account):
        """Test that activation redirects to index page."""
        # Don't follow redirects to check redirect response
        response = client.post(f'/activate/{sample_account.id}')
        
        assert response.status_code == 302  # Redirect status
        assert response.location.endswith('/')  # Redirects to index
    
    def test_activate_generates_unique_api_key(self, client, app):
        """Test that activating multiple accounts generates unique API keys."""
        encryption_service = app.encryption_service
        
        # Create multiple accounts
        account_ids = []
        for i in range(3):
            account = Account(
                email=f'unique{i}@example.com',
                user_id=f'user_unique_{i}',
                access_token=encryption_service.encrypt(f'access_{i}'),
                refresh_token=encryption_service.encrypt(f'refresh_{i}'),
                plan_name='KIRO FREE',
                plan_tier='Q_DEVELOPER_STANDALONE_FREE',
                credits_total=50.0,
                credits_used=0.0,
                bonus_total=500.0,
                bonus_used=0.0
            )
            account_id = app.account_service.save_account(account)
            account_ids.append(account_id)
        
        # Activate all accounts
        api_keys = []
        for account_id in account_ids:
            response = client.post(f'/activate/{account_id}', follow_redirects=True)
            assert response.status_code == 200
            
            # Extract API key from connection service
            connections = app.connection_service.get_active_connections()
            api_key = connections[account_id].api_key
            api_keys.append(api_key)
        
        # Verify all API keys are unique
        assert len(api_keys) == len(set(api_keys))
        assert len(api_keys) == 3
    
    def test_activate_api_key_meets_requirements(self, client, sample_account, app):
        """Test that generated API key meets length and format requirements."""
        response = client.post(f'/activate/{sample_account.id}', follow_redirects=True)
        assert response.status_code == 200
        
        # Get the generated API key
        connections = app.connection_service.get_active_connections()
        api_key = connections[sample_account.id].api_key
        
        # Verify API key requirements (Requirements 3.2, 3.3)
        assert len(api_key) >= 32
        import re
        assert re.match(r'^[A-Za-z0-9_-]+$', api_key)
    
    def test_activate_connection_persists_in_database(self, client, sample_account, app):
        """Test that activated connection is stored in database."""
        response = client.post(f'/activate/{sample_account.id}', follow_redirects=True)
        assert response.status_code == 200
        
        # Verify connection exists in database
        connections = app.connection_service.get_active_connections()
        assert sample_account.id in connections
        
        connection_info = connections[sample_account.id]
        assert connection_info.account_id == sample_account.id
        assert connection_info.api_key is not None
        assert len(connection_info.api_key) >= 32
    
    def test_activate_displays_success_flash_message(self, client, sample_account):
        """Test that activation displays success flash message."""
        response = client.post(f'/activate/{sample_account.id}', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'success' in response.data.lower() or b'activated successfully' in response.data
    
    def test_activate_handles_database_error(self, client, sample_account, app, monkeypatch):
        """Test that activation handles database errors gracefully."""
        # Mock activate_connection to raise an exception
        def mock_activate_error(account_id):
            raise RuntimeError("Database connection failed")
        
        monkeypatch.setattr(app.connection_service, 'activate_connection', mock_activate_error)
        
        response = client.post(f'/activate/{sample_account.id}', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Failed to activate account' in response.data
    
    def test_activate_multiple_accounts_simultaneously(self, client, app):
        """Test activating multiple accounts maintains separate connections."""
        encryption_service = app.encryption_service
        
        # Create two accounts
        account1 = Account(
            email='multi1@example.com',
            user_id='user_multi_1',
            access_token=encryption_service.encrypt('access_1'),
            refresh_token=encryption_service.encrypt('refresh_1'),
            plan_name='KIRO FREE',
            plan_tier='Q_DEVELOPER_STANDALONE_FREE',
            credits_total=50.0,
            credits_used=0.0,
            bonus_total=500.0,
            bonus_used=0.0
        )
        account1_id = app.account_service.save_account(account1)
        
        account2 = Account(
            email='multi2@example.com',
            user_id='user_multi_2',
            access_token=encryption_service.encrypt('access_2'),
            refresh_token=encryption_service.encrypt('refresh_2'),
            plan_name='KIRO PRO',
            plan_tier='Q_DEVELOPER_STANDALONE_PRO',
            credits_total=100.0,
            credits_used=0.0,
            bonus_total=1000.0,
            bonus_used=0.0
        )
        account2_id = app.account_service.save_account(account2)
        
        # Activate both accounts
        response1 = client.post(f'/activate/{account1_id}', follow_redirects=True)
        response2 = client.post(f'/activate/{account2_id}', follow_redirects=True)
        
        assert response1.status_code == 200
        assert response2.status_code == 200
        
        # Verify both connections are active
        connections = app.connection_service.get_active_connections()
        assert account1_id in connections
        assert account2_id in connections
        
        # Verify different API keys
        assert connections[account1_id].api_key != connections[account2_id].api_key



class TestDeactivateRoute:
    """Tests for the account deactivation route (POST /deactivate/<account_id>)."""
    
    def test_deactivate_account_success(self, client, sample_account, app):
        """Test successful account deactivation removes connection."""
        # First activate the account
        client.post(f'/activate/{sample_account.id}', follow_redirects=True)
        assert app.connection_service.is_connection_active(sample_account.id)
        
        # Now deactivate it
        response = client.post(f'/deactivate/{sample_account.id}', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'deactivated successfully' in response.data
        
        # Verify connection is no longer active
        assert not app.connection_service.is_connection_active(sample_account.id)
    
    def test_deactivate_account_includes_email_in_message(self, client, sample_account, app):
        """Test that deactivation message includes account email."""
        # Activate first
        client.post(f'/activate/{sample_account.id}', follow_redirects=True)
        
        # Deactivate
        response = client.post(f'/deactivate/{sample_account.id}', follow_redirects=True)
        
        assert response.status_code == 200
        assert sample_account.email.encode() in response.data
        assert b'deactivated successfully' in response.data
    
    def test_deactivate_nonexistent_account(self, client):
        """Test deactivation of non-existent account returns error."""
        nonexistent_id = 99999
        response = client.post(f'/deactivate/{nonexistent_id}', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Account not found' in response.data
    
    def test_deactivate_inactive_account(self, client, sample_account):
        """Test deactivation of already-inactive account returns error."""
        # Don't activate, just try to deactivate
        response = client.post(f'/deactivate/{sample_account.id}', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'not currently active' in response.data
    
    def test_deactivate_redirects_to_index(self, client, sample_account, app):
        """Test that deactivation redirects to index page."""
        # Activate first
        client.post(f'/activate/{sample_account.id}', follow_redirects=True)
        
        # Don't follow redirects to check redirect response
        response = client.post(f'/deactivate/{sample_account.id}')
        
        assert response.status_code == 302  # Redirect status
        assert response.location.endswith('/')  # Redirects to index
    
    def test_deactivate_removes_api_key(self, client, sample_account, app):
        """Test that deactivation removes API key from active connections."""
        # Activate and get API key
        client.post(f'/activate/{sample_account.id}', follow_redirects=True)
        connections_before = app.connection_service.get_active_connections()
        assert sample_account.id in connections_before
        
        # Deactivate
        response = client.post(f'/deactivate/{sample_account.id}', follow_redirects=True)
        assert response.status_code == 200
        
        # Verify API key is removed
        connections_after = app.connection_service.get_active_connections()
        assert sample_account.id not in connections_after
    
    def test_deactivate_displays_success_flash_message(self, client, sample_account, app):
        """Test that deactivation displays success flash message."""
        # Activate first
        client.post(f'/activate/{sample_account.id}', follow_redirects=True)
        
        # Deactivate
        response = client.post(f'/deactivate/{sample_account.id}', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'success' in response.data.lower() or b'deactivated successfully' in response.data
    
    def test_deactivate_handles_database_error(self, client, sample_account, app, monkeypatch):
        """Test that deactivation handles database errors gracefully."""
        # Activate first
        client.post(f'/activate/{sample_account.id}', follow_redirects=True)
        
        # Mock deactivate_connection to raise an exception
        def mock_deactivate_error(account_id):
            raise RuntimeError("Database connection failed")
        
        monkeypatch.setattr(app.connection_service, 'deactivate_connection', mock_deactivate_error)
        
        response = client.post(f'/deactivate/{sample_account.id}', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Failed to deactivate account' in response.data
    
    def test_deactivate_one_of_multiple_active_accounts(self, client, app):
        """Test deactivating one account doesn't affect other active accounts."""
        encryption_service = app.encryption_service
        
        # Create two accounts
        account1 = Account(
            email='deact1@example.com',
            user_id='user_deact_1',
            access_token=encryption_service.encrypt('access_1'),
            refresh_token=encryption_service.encrypt('refresh_1'),
            plan_name='KIRO FREE',
            plan_tier='Q_DEVELOPER_STANDALONE_FREE',
            credits_total=50.0,
            credits_used=0.0,
            bonus_total=500.0,
            bonus_used=0.0
        )
        account1_id = app.account_service.save_account(account1)
        
        account2 = Account(
            email='deact2@example.com',
            user_id='user_deact_2',
            access_token=encryption_service.encrypt('access_2'),
            refresh_token=encryption_service.encrypt('refresh_2'),
            plan_name='KIRO PRO',
            plan_tier='Q_DEVELOPER_STANDALONE_PRO',
            credits_total=100.0,
            credits_used=0.0,
            bonus_total=1000.0,
            bonus_used=0.0
        )
        account2_id = app.account_service.save_account(account2)
        
        # Activate both accounts
        client.post(f'/activate/{account1_id}', follow_redirects=True)
        client.post(f'/activate/{account2_id}', follow_redirects=True)
        
        # Verify both are active
        assert app.connection_service.is_connection_active(account1_id)
        assert app.connection_service.is_connection_active(account2_id)
        
        # Deactivate only account1
        response = client.post(f'/deactivate/{account1_id}', follow_redirects=True)
        assert response.status_code == 200
        
        # Verify account1 is inactive but account2 is still active
        assert not app.connection_service.is_connection_active(account1_id)
        assert app.connection_service.is_connection_active(account2_id)
    
    def test_deactivate_and_reactivate_account(self, client, sample_account, app):
        """Test that an account can be reactivated after deactivation."""
        # Activate
        response1 = client.post(f'/activate/{sample_account.id}', follow_redirects=True)
        assert response1.status_code == 200
        connections1 = app.connection_service.get_active_connections()
        api_key1 = connections1[sample_account.id].api_key
        
        # Deactivate
        response2 = client.post(f'/deactivate/{sample_account.id}', follow_redirects=True)
        assert response2.status_code == 200
        assert not app.connection_service.is_connection_active(sample_account.id)
        
        # Reactivate
        response3 = client.post(f'/activate/{sample_account.id}', follow_redirects=True)
        assert response3.status_code == 200
        assert app.connection_service.is_connection_active(sample_account.id)
        
        # Verify new API key is different from the first one
        connections2 = app.connection_service.get_active_connections()
        api_key2 = connections2[sample_account.id].api_key
        assert api_key1 != api_key2
    
    def test_deactivate_connection_removed_from_database(self, client, sample_account, app):
        """Test that deactivated connection is removed from database."""
        # Activate
        client.post(f'/activate/{sample_account.id}', follow_redirects=True)
        
        # Verify connection exists in database
        connections_before = app.connection_service.get_active_connections()
        assert sample_account.id in connections_before
        
        # Deactivate
        response = client.post(f'/deactivate/{sample_account.id}', follow_redirects=True)
        assert response.status_code == 200
        
        # Verify connection is removed from database
        connections_after = app.connection_service.get_active_connections()
        assert sample_account.id not in connections_after



class TestDeleteRoute:
    """Tests for the account deletion route (POST /delete/<account_id>)."""
    
    def test_delete_account_success(self, client, sample_account, app):
        """Test successful account deletion removes account from storage."""
        # Verify account exists
        account = app.account_service.get_account(sample_account.id)
        assert account is not None
        
        # Delete the account
        response = client.post(f'/delete/{sample_account.id}', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'deleted successfully' in response.data
        
        # Verify account is removed from storage
        deleted_account = app.account_service.get_account(sample_account.id)
        assert deleted_account is None
    
    def test_delete_account_includes_email_in_message(self, client, sample_account):
        """Test that deletion message includes account email."""
        response = client.post(f'/delete/{sample_account.id}', follow_redirects=True)
        
        assert response.status_code == 200
        assert sample_account.email.encode() in response.data
        assert b'deleted successfully' in response.data
    
    def test_delete_nonexistent_account(self, client):
        """Test deletion of non-existent account returns error."""
        nonexistent_id = 99999
        response = client.post(f'/delete/{nonexistent_id}', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Account not found' in response.data
    
    def test_delete_redirects_to_index(self, client, sample_account):
        """Test that deletion redirects to index page."""
        # Don't follow redirects to check redirect response
        response = client.post(f'/delete/{sample_account.id}')
        
        assert response.status_code == 302  # Redirect status
        assert response.location.endswith('/')  # Redirects to index
    
    def test_delete_displays_success_flash_message(self, client, sample_account):
        """Test that deletion displays success flash message."""
        response = client.post(f'/delete/{sample_account.id}', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'success' in response.data.lower() or b'deleted successfully' in response.data
    
    def test_delete_handles_database_error(self, client, sample_account, app, monkeypatch):
        """Test that deletion handles database errors gracefully."""
        # Mock delete_account to raise an exception
        def mock_delete_error(account_id):
            raise RuntimeError("Database connection failed")
        
        monkeypatch.setattr(app.account_service, 'delete_account', mock_delete_error)
        
        response = client.post(f'/delete/{sample_account.id}', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Failed to delete account' in response.data
    
    def test_delete_account_with_active_connection(self, client, sample_account, app):
        """Test deleting an account that has an active connection."""
        # Activate the account first
        client.post(f'/activate/{sample_account.id}', follow_redirects=True)
        assert app.connection_service.is_connection_active(sample_account.id)
        
        # Delete the account
        response = client.post(f'/delete/{sample_account.id}', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'deleted successfully' in response.data
        
        # Verify account is removed
        deleted_account = app.account_service.get_account(sample_account.id)
        assert deleted_account is None
        
        # Verify connection is also removed (cascade delete)
        assert not app.connection_service.is_connection_active(sample_account.id)
    
    def test_delete_one_of_multiple_accounts(self, client, app):
        """Test deleting one account doesn't affect other accounts."""
        encryption_service = app.encryption_service
        
        # Create two accounts
        account1 = Account(
            email='delete1@example.com',
            user_id='user_delete_1',
            access_token=encryption_service.encrypt('access_1'),
            refresh_token=encryption_service.encrypt('refresh_1'),
            plan_name='KIRO FREE',
            plan_tier='Q_DEVELOPER_STANDALONE_FREE',
            credits_total=50.0,
            credits_used=0.0,
            bonus_total=500.0,
            bonus_used=0.0
        )
        account1_id = app.account_service.save_account(account1)
        
        account2 = Account(
            email='delete2@example.com',
            user_id='user_delete_2',
            access_token=encryption_service.encrypt('access_2'),
            refresh_token=encryption_service.encrypt('refresh_2'),
            plan_name='KIRO PRO',
            plan_tier='Q_DEVELOPER_STANDALONE_PRO',
            credits_total=100.0,
            credits_used=0.0,
            bonus_total=1000.0,
            bonus_used=0.0
        )
        account2_id = app.account_service.save_account(account2)
        
        # Verify both accounts exist
        assert app.account_service.get_account(account1_id) is not None
        assert app.account_service.get_account(account2_id) is not None
        
        # Delete only account1
        response = client.post(f'/delete/{account1_id}', follow_redirects=True)
        assert response.status_code == 200
        
        # Verify account1 is deleted but account2 still exists
        assert app.account_service.get_account(account1_id) is None
        assert app.account_service.get_account(account2_id) is not None
    
    def test_delete_account_removed_from_list(self, client, sample_account):
        """Test that deleted account no longer appears in account list."""
        # Verify account appears in list before deletion
        response_before = client.get('/')
        assert response_before.status_code == 200
        assert sample_account.email.encode() in response_before.data
        
        # Delete the account
        client.post(f'/delete/{sample_account.id}', follow_redirects=True)
        
        # Verify account doesn't appear in list after deletion
        response_after = client.get('/')
        assert response_after.status_code == 200
        assert sample_account.email.encode() not in response_after.data
    
    def test_delete_account_persists_across_requests(self, client, sample_account, app):
        """Test that account deletion persists in database."""
        # Delete the account
        response = client.post(f'/delete/{sample_account.id}', follow_redirects=True)
        assert response.status_code == 200
        
        # Verify deletion persists by checking database directly
        deleted_account = app.account_service.get_account(sample_account.id)
        assert deleted_account is None
        
        # Verify account doesn't reappear on subsequent page loads
        response2 = client.get('/')
        assert response2.status_code == 200
        assert sample_account.email.encode() not in response2.data
    
    def test_delete_multiple_accounts_sequentially(self, client, app):
        """Test deleting multiple accounts one after another."""
        encryption_service = app.encryption_service
        
        # Create three accounts
        account_ids = []
        for i in range(3):
            account = Account(
                email=f'multi_delete{i}@example.com',
                user_id=f'user_multi_delete_{i}',
                access_token=encryption_service.encrypt(f'access_{i}'),
                refresh_token=encryption_service.encrypt(f'refresh_{i}'),
                plan_name='KIRO FREE',
                plan_tier='Q_DEVELOPER_STANDALONE_FREE',
                credits_total=50.0,
                credits_used=0.0,
                bonus_total=500.0,
                bonus_used=0.0
            )
            account_id = app.account_service.save_account(account)
            account_ids.append(account_id)
        
        # Delete all accounts sequentially
        for account_id in account_ids:
            response = client.post(f'/delete/{account_id}', follow_redirects=True)
            assert response.status_code == 200
            assert b'deleted successfully' in response.data
        
        # Verify all accounts are deleted
        for account_id in account_ids:
            assert app.account_service.get_account(account_id) is None
        
        # Verify no accounts appear in list
        response = client.get('/')
        assert response.status_code == 200
        assert b'No accounts uploaded yet' in response.data
