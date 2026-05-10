"""
End-to-end tests for Kiro Account Manager.

Tests complete user journeys and system behavior including:
- Complete user journey: start → upload → activate → deactivate → delete
- Error scenarios with recovery
- Multi-account workflows
- System resilience and error handling
"""

import pytest
import json
import os
import tempfile
from io import BytesIO
from app import create_app
from storage.database import Database
from services.encryption_service import EncryptionService


@pytest.fixture
def temp_db_path():
    """Create a temporary database file for E2E testing."""
    with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
        db_path = tmp.name
    yield db_path
    # Cleanup
    if os.path.exists(db_path):
        os.unlink(db_path)


@pytest.fixture
def app():
    """Create test Flask application with in-memory database."""
    os.environ['SECRET_KEY'] = 'test-secret-key-for-e2e-testing'
    os.environ['DATABASE_PATH'] = ':memory:'
    os.environ['ENCRYPTION_KEY'] = EncryptionService.generate_key().decode('utf-8')
    
    app = create_app()
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = False
    
    return app


@pytest.fixture
def client(app):
    """Create test client for making requests."""
    return app.test_client()


class TestCompleteUserJourney:
    """Test complete user journey from start to finish."""
    
    def test_full_lifecycle_single_account(self, client, app):
        """
        Test complete lifecycle: start → upload → activate → deactivate → delete.
        
        Requirements: 1.1, 1.2, 1.4, 1.7, 1.8, 2.1, 2.2, 2.3, 2.4, 2.6, 5.1, 5.7, 10.7
        """
        # Step 1: Start application - verify empty state
        response = client.get('/')
        assert response.status_code == 200
        assert b'Kiro Account Manager' in response.data
        assert b'No accounts uploaded yet' in response.data
        
        # Step 2: Upload account JSON file
        account_json = {
            'email': 'journey@example.com',
            'user_id': 'user_journey_123',
            'access_token': 'access_token_journey',
            'refresh_token': 'refresh_token_journey',
            'plan_name': 'KIRO FREE',
            'plan_tier': 'Q_DEVELOPER_STANDALONE_FREE',
            'credits_total': 50.0,
            'credits_used': 5.0,
            'bonus_total': 500.0,
            'bonus_used': 25.0
        }
        
        data = {
            'file': (BytesIO(json.dumps(account_json).encode()), 'account.json')
        }
        
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        assert response.status_code == 200
        assert b'Successfully uploaded 1 account' in response.data
        
        # Step 3: Verify account appears in list
        assert b'journey@example.com' in response.data
        assert b'user_journey_123' in response.data
        assert b'KIRO FREE' in response.data
        assert b'5.0' in response.data  # credits_used
        assert b'50.0' in response.data  # credits_total
        assert b'Inactive' in response.data
        
        # Step 4: Activate account
        accounts = app.account_service.get_all_accounts()
        assert len(accounts) == 1
        account_id = accounts[0].id
        
        response = client.post(f'/activate/{account_id}', follow_redirects=True)
        assert response.status_code == 200
        assert b'activated successfully' in response.data
        assert b'API Key:' in response.data
        
        # Step 5: Verify API key displayed and account is active
        connections = app.connection_service.get_active_connections()
        assert account_id in connections
        api_key = connections[account_id].api_key
        assert api_key.encode() in response.data
        assert b'Active' in response.data
        
        # Step 6: Deactivate account
        response = client.post(f'/deactivate/{account_id}', follow_redirects=True)
        assert response.status_code == 200
        assert b'deactivated successfully' in response.data
        
        # Step 7: Verify connection removed and account is inactive
        assert not app.connection_service.is_connection_active(account_id)
        assert b'Inactive' in response.data
        
        # Step 8: Delete account
        response = client.post(f'/delete/{account_id}', follow_redirects=True)
        assert response.status_code == 200
        assert b'deleted successfully' in response.data
        
        # Step 9: Verify account removed from list
        accounts = app.account_service.get_all_accounts()
        assert len(accounts) == 0
        assert b'No accounts uploaded yet' in response.data
    
    def test_full_lifecycle_multiple_accounts(self, client, app):
        """
        Test complete lifecycle with multiple accounts.
        
        Requirements: 1.7, 2.2, 5.1, 5.6, 5.7, 10.7
        """
        # Upload 3 accounts
        accounts_json = [
            {
                'email': f'multi{i}@example.com',
                'user_id': f'user_multi_{i}',
                'access_token': f'access_multi_{i}',
                'refresh_token': f'refresh_multi_{i}',
                'plan_name': ['KIRO FREE', 'KIRO PRO', 'KIRO ENTERPRISE'][i]
            }
            for i in range(3)
        ]
        
        data = {
            'file': (BytesIO(json.dumps(accounts_json).encode()), 'accounts.json')
        }
        
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        assert b'Successfully uploaded 3 accounts' in response.data
        
        # Verify all accounts in list
        assert b'multi0@example.com' in response.data
        assert b'multi1@example.com' in response.data
        assert b'multi2@example.com' in response.data
        
        # Activate all accounts
        accounts = app.account_service.get_all_accounts()
        for account in accounts:
            response = client.post(f'/activate/{account.id}', follow_redirects=True)
            assert b'activated successfully' in response.data
        
        # Verify all active
        response = client.get('/')
        assert response.data.count(b'Active') == 3
        
        # Deactivate one account
        response = client.post(f'/deactivate/{accounts[1].id}', follow_redirects=True)
        assert b'deactivated successfully' in response.data
        
        # Verify 2 active, 1 inactive
        response = client.get('/')
        assert response.data.count(b'Active') == 2
        
        # Delete one account
        response = client.post(f'/delete/{accounts[0].id}', follow_redirects=True)
        assert b'deleted successfully' in response.data
        
        # Verify 2 accounts remain
        remaining = app.account_service.get_all_accounts()
        assert len(remaining) == 2


class TestErrorScenariosWithRecovery:
    """Test error scenarios and recovery paths."""
    
    def test_invalid_json_then_valid_upload(self, client):
        """
        Test uploading invalid JSON then recovering with valid upload.
        
        Requirements: 1.5, 1.7
        """
        # Upload invalid JSON
        invalid_json = b'{"email": "test@example.com", invalid}'
        
        data = {
            'file': (BytesIO(invalid_json), 'invalid.json')
        }
        
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        assert b'Invalid JSON syntax' in response.data
        
        # Recover with valid JSON
        valid_json = {
            'email': 'recovery@example.com',
            'user_id': 'user_recovery',
            'access_token': 'access_recovery',
            'refresh_token': 'refresh_recovery',
            'plan_name': 'KIRO FREE'
        }
        
        data = {
            'file': (BytesIO(json.dumps(valid_json).encode()), 'valid.json')
        }
        
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        assert b'Successfully uploaded 1 account' in response.data
        assert b'recovery@example.com' in response.data
    
    def test_missing_fields_then_complete_upload(self, client):
        """
        Test uploading incomplete JSON then recovering with complete data.
        
        Requirements: 1.6, 1.7
        """
        # Upload incomplete JSON
        incomplete_json = {
            'email': 'incomplete@example.com',
            'user_id': 'user_incomplete'
            # Missing required fields
        }
        
        data = {
            'file': (BytesIO(json.dumps(incomplete_json).encode()), 'incomplete.json')
        }
        
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        assert b'Missing required fields' in response.data
        
        # Recover with complete JSON
        complete_json = {
            'email': 'complete@example.com',
            'user_id': 'user_complete',
            'access_token': 'access_complete',
            'refresh_token': 'refresh_complete',
            'plan_name': 'KIRO FREE'
        }
        
        data = {
            'file': (BytesIO(json.dumps(complete_json).encode()), 'complete.json')
        }
        
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        assert b'Successfully uploaded 1 account' in response.data
        assert b'complete@example.com' in response.data
    
    def test_activate_nonexistent_then_valid_activation(self, client, app):
        """
        Test activating non-existent account then valid account.
        
        Requirements: 5.1, 5.5
        """
        # Try to activate non-existent account
        response = client.post('/activate/99999', follow_redirects=True)
        assert b'Account not found' in response.data
        
        # Upload and activate valid account
        account_json = {
            'email': 'valid@example.com',
            'user_id': 'user_valid',
            'access_token': 'access_valid',
            'refresh_token': 'refresh_valid',
            'plan_name': 'KIRO FREE'
        }
        
        data = {
            'file': (BytesIO(json.dumps(account_json).encode()), 'account.json')
        }
        client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        accounts = app.account_service.get_all_accounts()
        account_id = accounts[0].id
        
        response = client.post(f'/activate/{account_id}', follow_redirects=True)
        assert b'activated successfully' in response.data
    
    def test_double_activation_attempt(self, client, app):
        """
        Test attempting to activate already-active account.
        
        Requirements: 5.1, 5.5
        """
        # Upload and activate account
        account_json = {
            'email': 'double@example.com',
            'user_id': 'user_double',
            'access_token': 'access_double',
            'refresh_token': 'refresh_double',
            'plan_name': 'KIRO FREE'
        }
        
        data = {
            'file': (BytesIO(json.dumps(account_json).encode()), 'account.json')
        }
        client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        accounts = app.account_service.get_all_accounts()
        account_id = accounts[0].id
        
        # First activation
        response = client.post(f'/activate/{account_id}', follow_redirects=True)
        assert b'activated successfully' in response.data
        
        # Second activation attempt
        response = client.post(f'/activate/{account_id}', follow_redirects=True)
        assert b'already active' in response.data
        
        # Verify still only one connection
        connections = app.connection_service.get_active_connections()
        assert len(connections) == 1
    
    def test_deactivate_inactive_account(self, client, app):
        """
        Test attempting to deactivate inactive account.
        
        Requirements: 5.7
        """
        # Upload account (don't activate)
        account_json = {
            'email': 'inactive@example.com',
            'user_id': 'user_inactive',
            'access_token': 'access_inactive',
            'refresh_token': 'refresh_inactive',
            'plan_name': 'KIRO FREE'
        }
        
        data = {
            'file': (BytesIO(json.dumps(account_json).encode()), 'account.json')
        }
        client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        accounts = app.account_service.get_all_accounts()
        account_id = accounts[0].id
        
        # Try to deactivate inactive account
        response = client.post(f'/deactivate/{account_id}', follow_redirects=True)
        assert b'not currently active' in response.data


class TestMultiAccountWorkflows:
    """Test complex multi-account workflows."""
    
    def test_sequential_upload_and_activation(self, client, app):
        """
        Test uploading and activating accounts sequentially.
        
        Requirements: 1.7, 5.1, 5.6
        """
        # Upload and activate 3 accounts one by one
        for i in range(3):
            account_json = {
                'email': f'sequential{i}@example.com',
                'user_id': f'user_seq_{i}',
                'access_token': f'access_seq_{i}',
                'refresh_token': f'refresh_seq_{i}',
                'plan_name': 'KIRO FREE'
            }
            
            data = {
                'file': (BytesIO(json.dumps(account_json).encode()), f'account{i}.json')
            }
            
            # Upload
            response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
            assert b'Successfully uploaded 1 account' in response.data
            
            # Get the newly uploaded account
            accounts = app.account_service.get_all_accounts()
            new_account = [acc for acc in accounts if acc.email == f'sequential{i}@example.com'][0]
            
            # Activate
            response = client.post(f'/activate/{new_account.id}', follow_redirects=True)
            assert b'activated successfully' in response.data
        
        # Verify all 3 accounts are active
        connections = app.connection_service.get_active_connections()
        assert len(connections) == 3
        
        # Verify all API keys are unique
        api_keys = [conn.api_key for conn in connections.values()]
        assert len(set(api_keys)) == 3
    
    def test_mixed_operations_workflow(self, client, app):
        """
        Test mixed operations: upload, activate, upload more, deactivate, delete.
        
        Requirements: 1.7, 2.2, 5.1, 5.6, 5.7, 10.7
        """
        # Upload 2 accounts
        accounts_json = [
            {
                'email': 'mixed1@example.com',
                'user_id': 'user_mixed_1',
                'access_token': 'access_mixed_1',
                'refresh_token': 'refresh_mixed_1',
                'plan_name': 'KIRO FREE'
            },
            {
                'email': 'mixed2@example.com',
                'user_id': 'user_mixed_2',
                'access_token': 'access_mixed_2',
                'refresh_token': 'refresh_mixed_2',
                'plan_name': 'KIRO PRO'
            }
        ]
        
        data = {
            'file': (BytesIO(json.dumps(accounts_json).encode()), 'accounts1.json')
        }
        client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        # Activate first account
        accounts = app.account_service.get_all_accounts()
        client.post(f'/activate/{accounts[0].id}', follow_redirects=True)
        
        # Upload 2 more accounts
        more_accounts_json = [
            {
                'email': 'mixed3@example.com',
                'user_id': 'user_mixed_3',
                'access_token': 'access_mixed_3',
                'refresh_token': 'refresh_mixed_3',
                'plan_name': 'KIRO ENTERPRISE'
            },
            {
                'email': 'mixed4@example.com',
                'user_id': 'user_mixed_4',
                'access_token': 'access_mixed_4',
                'refresh_token': 'refresh_mixed_4',
                'plan_name': 'KIRO FREE'
            }
        ]
        
        data = {
            'file': (BytesIO(json.dumps(more_accounts_json).encode()), 'accounts2.json')
        }
        client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        # Verify 4 accounts total
        accounts = app.account_service.get_all_accounts()
        assert len(accounts) == 4
        
        # Activate accounts 2 and 3
        client.post(f'/activate/{accounts[1].id}', follow_redirects=True)
        client.post(f'/activate/{accounts[2].id}', follow_redirects=True)
        
        # Verify 3 active connections
        connections = app.connection_service.get_active_connections()
        assert len(connections) == 3
        
        # Deactivate account 1
        client.post(f'/deactivate/{accounts[0].id}', follow_redirects=True)
        
        # Verify 2 active connections
        connections = app.connection_service.get_active_connections()
        assert len(connections) == 2
        
        # Delete account 4
        client.post(f'/delete/{accounts[3].id}', follow_redirects=True)
        
        # Verify 3 accounts remain
        remaining = app.account_service.get_all_accounts()
        assert len(remaining) == 3
    
    def test_activate_all_then_deactivate_all(self, client, app):
        """
        Test activating all accounts then deactivating all.
        
        Requirements: 5.1, 5.6, 5.7
        """
        # Upload 4 accounts
        accounts_json = [
            {
                'email': f'batch{i}@example.com',
                'user_id': f'user_batch_{i}',
                'access_token': f'access_batch_{i}',
                'refresh_token': f'refresh_batch_{i}',
                'plan_name': 'KIRO FREE'
            }
            for i in range(4)
        ]
        
        data = {
            'file': (BytesIO(json.dumps(accounts_json).encode()), 'accounts.json')
        }
        client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        # Activate all
        accounts = app.account_service.get_all_accounts()
        for account in accounts:
            client.post(f'/activate/{account.id}', follow_redirects=True)
        
        # Verify all active
        connections = app.connection_service.get_active_connections()
        assert len(connections) == 4
        
        # Deactivate all
        for account in accounts:
            client.post(f'/deactivate/{account.id}', follow_redirects=True)
        
        # Verify none active
        connections = app.connection_service.get_active_connections()
        assert len(connections) == 0
        
        # Verify all accounts still exist
        remaining = app.account_service.get_all_accounts()
        assert len(remaining) == 4


class TestSystemResilience:
    """Test system resilience and error handling."""
    
    def test_large_file_upload(self, client):
        """
        Test uploading file exceeding size limit.
        
        Requirements: 1.2
        """
        # Create a large JSON file (> 5MB)
        large_account = {
            'email': 'large@example.com',
            'user_id': 'user_large',
            'access_token': 'a' * (6 * 1024 * 1024),  # 6MB of 'a's
            'refresh_token': 'refresh_large',
            'plan_name': 'KIRO FREE'
        }
        
        data = {
            'file': (BytesIO(json.dumps(large_account).encode()), 'large.json')
        }
        
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        # Should reject file (either 413 or error message)
        assert response.status_code in [200, 413]
        if response.status_code == 200:
            assert b'too large' in response.data.lower() or b'error' in response.data.lower()
    
    def test_non_json_file_upload(self, client):
        """
        Test uploading non-JSON file.
        
        Requirements: 1.2, 1.3
        """
        data = {
            'file': (BytesIO(b'This is a text file'), 'document.txt')
        }
        
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Invalid file type' in response.data
        assert b'Only JSON files' in response.data
    
    def test_empty_file_upload(self, client):
        """
        Test uploading empty file.
        
        Requirements: 1.5
        """
        data = {
            'file': (BytesIO(b''), 'empty.json')
        }
        
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        assert response.status_code == 200
        # Should show some error
        assert b'error' in response.data.lower() or b'invalid' in response.data.lower()
    
    def test_health_check_endpoint(self, client):
        """
        Test health check endpoint returns correct status.
        
        Requirements: 6.6
        """
        response = client.get('/health')
        
        assert response.status_code == 200
        assert response.content_type == 'application/json'
        
        data = response.get_json()
        assert data['status'] == 'healthy'
        assert data['database'] == 'connected'
    
    def test_concurrent_operations(self, client, app):
        """
        Test multiple operations in quick succession.
        
        Requirements: 5.6
        """
        # Upload 3 accounts
        accounts_json = [
            {
                'email': f'concurrent{i}@example.com',
                'user_id': f'user_concurrent_{i}',
                'access_token': f'access_concurrent_{i}',
                'refresh_token': f'refresh_concurrent_{i}',
                'plan_name': 'KIRO FREE'
            }
            for i in range(3)
        ]
        
        data = {
            'file': (BytesIO(json.dumps(accounts_json).encode()), 'accounts.json')
        }
        client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        accounts = app.account_service.get_all_accounts()
        
        # Perform multiple operations quickly
        client.post(f'/activate/{accounts[0].id}')
        client.post(f'/activate/{accounts[1].id}')
        client.post(f'/activate/{accounts[2].id}')
        client.post(f'/deactivate/{accounts[0].id}')
        client.post(f'/activate/{accounts[0].id}')
        
        # Verify final state is consistent
        connections = app.connection_service.get_active_connections()
        assert len(connections) == 3
        
        # All accounts should be active
        for account in accounts:
            assert account.id in connections


class TestRealWorldScenarios:
    """Test real-world usage scenarios."""
    
    def test_real_kiro_account_json_structure(self, client, app):
        """
        Test uploading real Kiro account JSON structure.
        
        Requirements: 7.1, 7.3, 7.4
        """
        # Real Kiro account structure from protoncodex000_2026-05-09.json
        real_account = {
            "id": "kiro_test123",
            "email": "realuser@example.com",
            "user_id": "d-test123.user-id",
            "login_provider": "Github",
            "access_token": "aoaAAAAAGn-test-access-token",
            "refresh_token": "aorAAAAAGps-test-refresh-token",
            "token_type": "Bearer",
            "expires_at": 1778316664,
            "login_hint": "realuser@example.com",
            "plan_name": "KIRO FREE",
            "plan_tier": "Q_DEVELOPER_STANDALONE_FREE",
            "credits_total": 50.0,
            "credits_used": 0.0,
            "bonus_total": 500.0,
            "bonus_used": 0.0,
            "usage_reset_at": 1780272000,
            "bonus_expire_days": 24,
            "kiro_auth_token_raw": {
                "accessToken": "aoaAAAAAGn-test-access-token",
                "authMethod": "social",
                "email": "realuser@example.com"
            },
            "kiro_profile_raw": {
                "arn": "arn:aws:codewhisperer:us-east-1:123456789:profile/TEST",
                "name": "Github"
            },
            "kiro_usage_raw": {
                "daysUntilReset": 0,
                "nextDateReset": 1780272000.0
            }
        }
        
        data = {
            'file': (BytesIO(json.dumps(real_account).encode()), 'real_account.json')
        }
        
        response = client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        # Verify upload success
        assert response.status_code == 200
        assert b'Successfully uploaded 1 account' in response.data
        
        # Verify account data is displayed
        assert b'realuser@example.com' in response.data
        assert b'KIRO FREE' in response.data
        assert b'50.0' in response.data
        assert b'500.0' in response.data
        
        # Verify account can be activated
        accounts = app.account_service.get_all_accounts()
        account_id = accounts[0].id
        
        response = client.post(f'/activate/{account_id}', follow_redirects=True)
        assert b'activated successfully' in response.data
    
    def test_typical_user_workflow(self, client, app):
        """
        Test typical user workflow: upload 2 accounts, use one, switch to other.
        
        Requirements: 1.7, 5.1, 5.7
        """
        # Upload 2 accounts
        accounts_json = [
            {
                'email': 'work@example.com',
                'user_id': 'user_work',
                'access_token': 'access_work',
                'refresh_token': 'refresh_work',
                'plan_name': 'KIRO PRO'
            },
            {
                'email': 'personal@example.com',
                'user_id': 'user_personal',
                'access_token': 'access_personal',
                'refresh_token': 'refresh_personal',
                'plan_name': 'KIRO FREE'
            }
        ]
        
        data = {
            'file': (BytesIO(json.dumps(accounts_json).encode()), 'accounts.json')
        }
        client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        
        accounts = app.account_service.get_all_accounts()
        work_account = [acc for acc in accounts if acc.email == 'work@example.com'][0]
        personal_account = [acc for acc in accounts if acc.email == 'personal@example.com'][0]
        
        # Use work account
        client.post(f'/activate/{work_account.id}', follow_redirects=True)
        
        # Verify work account is active
        assert app.connection_service.is_connection_active(work_account.id)
        
        # Switch to personal account
        client.post(f'/deactivate/{work_account.id}', follow_redirects=True)
        client.post(f'/activate/{personal_account.id}', follow_redirects=True)
        
        # Verify only personal account is active
        assert not app.connection_service.is_connection_active(work_account.id)
        assert app.connection_service.is_connection_active(personal_account.id)
        
        # Switch back to work account
        client.post(f'/deactivate/{personal_account.id}', follow_redirects=True)
        client.post(f'/activate/{work_account.id}', follow_redirects=True)
        
        # Verify only work account is active
        assert app.connection_service.is_connection_active(work_account.id)
        assert not app.connection_service.is_connection_active(personal_account.id)
