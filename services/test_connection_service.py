"""
Unit tests for ConnectionService.

Tests the API key generation functionality and connection management.
"""

import re
import pytest
from hypothesis import given, strategies as st
from storage.database import Database
from storage.models import Account
from services.connection_service import ConnectionService


def create_test_account(email='user@example.com', user_id='user_123', **kwargs):
    """Helper function to create a test Account with default values."""
    defaults = {
        'email': email,
        'user_id': user_id,
        'access_token': 'encrypted_access_token',
        'refresh_token': 'encrypted_refresh_token',
        'plan_name': 'KIRO FREE',
        'plan_tier': 'Q_DEVELOPER_STANDALONE_FREE',
        'credits_total': 50.0,
        'credits_used': 0.0,
        'bonus_total': 500.0,
        'bonus_used': 0.0
    }
    defaults.update(kwargs)
    return Account(**defaults)


@pytest.fixture
def database():
    """Create an in-memory database for testing."""
    db = Database(':memory:')
    db.initialize_schema()
    return db


@pytest.fixture
def connection_service(database):
    """Create a ConnectionService instance for testing."""
    return ConnectionService(database)


class TestConnectionService:
    """Test suite for ConnectionService class."""
    
    def test_init_with_database(self, database):
        """Test ConnectionService initialization with database reference."""
        service = ConnectionService(database)
        assert service.database is database
    
    def test_generate_api_key_returns_string(self, connection_service):
        """Test that generate_api_key returns a string."""
        api_key = connection_service.generate_api_key()
        assert isinstance(api_key, str)
    
    def test_generate_api_key_minimum_length(self, connection_service):
        """
        Test that generated API keys are at least 32 characters long.
        
        Requirements: 3.2
        """
        api_key = connection_service.generate_api_key()
        assert len(api_key) >= 32, f"API key length {len(api_key)} is less than 32"
    
    def test_generate_api_key_url_safe_format(self, connection_service):
        """
        Test that generated API keys contain only URL-safe alphanumeric characters.
        
        URL-safe characters include: A-Z, a-z, 0-9, hyphen (-), and underscore (_)
        
        Requirements: 3.3
        """
        api_key = connection_service.generate_api_key()
        # URL-safe base64 uses A-Z, a-z, 0-9, -, and _
        pattern = r'^[A-Za-z0-9_-]+$'
        assert re.match(pattern, api_key), f"API key '{api_key}' contains non-URL-safe characters"
    
    def test_generate_api_key_multiple_calls_produce_different_keys(self, connection_service):
        """
        Test that multiple calls to generate_api_key produce different keys.
        
        This tests the randomness of the key generation.
        """
        keys = [connection_service.generate_api_key() for _ in range(10)]
        # All keys should be unique
        assert len(keys) == len(set(keys)), "Generated API keys are not unique"
    
    def test_generate_api_key_actual_length(self, connection_service):
        """
        Test the actual length of generated API keys.
        
        secrets.token_urlsafe(32) generates 32 random bytes and encodes them
        as base64, resulting in 43 characters.
        """
        api_key = connection_service.generate_api_key()
        # token_urlsafe(32) produces 43 characters
        assert len(api_key) == 43, f"Expected 43 characters, got {len(api_key)}"
    
    def test_generate_api_key_no_padding(self, connection_service):
        """
        Test that generated API keys don't contain base64 padding characters.
        
        URL-safe base64 encoding should not include '=' padding.
        """
        api_key = connection_service.generate_api_key()
        assert '=' not in api_key, "API key should not contain padding characters"
    
    def test_generate_api_key_entropy(self, connection_service):
        """
        Test that generated API keys have sufficient entropy.
        
        Generate 100 keys and verify they are all unique, demonstrating
        the cryptographic randomness of the generation.
        """
        keys = [connection_service.generate_api_key() for _ in range(100)]
        assert len(keys) == len(set(keys)), "Generated API keys lack sufficient entropy"


# Property-Based Tests

class TestConnectionServiceProperties:
    """Property-based tests for ConnectionService using Hypothesis."""
    
    @given(st.integers(min_value=1, max_value=100))
    def test_property_api_key_format(self, iteration: int):
        """
        Property 2: API Key Format
        
        **Validates: Requirements 3.2, 3.3**
        
        For any number of iterations, all generated API keys must:
        1. Be at least 32 characters long (Requirement 3.2)
        2. Match the regex pattern ^[A-Za-z0-9_-]+$ (Requirement 3.3)
        
        This property test verifies that the API key generation consistently
        produces keys that meet the format requirements across many iterations.
        
        Feature: kiro-account-manager-gui
        """
        # Create a fresh database and service for each iteration
        db = Database(':memory:')
        db.initialize_schema()
        service = ConnectionService(db)
        
        # Generate an API key
        api_key = service.generate_api_key()
        
        # Property 1: API key must be at least 32 characters long
        assert len(api_key) >= 32, (
            f"API key length {len(api_key)} is less than 32 characters. "
            f"Requirement 3.2 violated."
        )
        
        # Property 2: API key must match the URL-safe alphanumeric pattern
        pattern = r'^[A-Za-z0-9_-]+$'
        assert re.match(pattern, api_key), (
            f"API key '{api_key}' does not match pattern {pattern}. "
            f"Requirement 3.3 violated."
        )
    
    @given(st.integers(min_value=10, max_value=100))
    def test_property_api_key_uniqueness(self, count: int):
        """
        Property 3: API Key Uniqueness
        
        **Validates: Requirements 3.4, 3.5**
        
        For any number of generated API keys (between 10 and 100), all keys
        must be unique with no duplicates. This verifies that the API key
        generation has sufficient entropy and randomness to avoid collisions.
        
        Requirements:
        - 3.4: THE Account_Manager SHALL verify that the generated API_Key 
               is unique across all active connections
        - 3.5: IF the generated API_Key is not unique, THEN THE Account_Manager 
               SHALL generate a new API_Key
        
        This property test generates multiple API keys and verifies that all
        are unique, demonstrating the cryptographic randomness and collision
        resistance of the key generation algorithm.
        
        Feature: kiro-account-manager-gui
        """
        # Create a fresh database and service
        db = Database(':memory:')
        db.initialize_schema()
        service = ConnectionService(db)
        
        # Generate multiple API keys
        keys = [service.generate_api_key() for _ in range(count)]
        
        # Property: All generated keys must be unique (no duplicates)
        unique_keys = set(keys)
        assert len(keys) == len(unique_keys), (
            f"Generated {count} API keys but only {len(unique_keys)} are unique. "
            f"Duplicates found: {[k for k in keys if keys.count(k) > 1]}. "
            f"Requirements 3.4 and 3.5 violated - API keys must be unique."
        )


class TestConnectionManagement:
    """Test suite for connection management methods."""
    
    def test_activate_connection_generates_unique_key(self, database, connection_service):
        """
        Test that activate_connection generates a unique API key and stores the connection.
        
        Requirements: 5.1, 5.2
        """
        # Create a test account
        account = create_test_account(email='test@example.com')
        account_id = database.insert_account(account)
        
        # Activate connection
        api_key = connection_service.activate_connection(account_id)
        
        # Verify API key is valid format
        assert isinstance(api_key, str)
        assert len(api_key) >= 32
        
        # Verify connection is stored in database
        connection = database.get_connection_by_api_key(api_key)
        assert connection is not None
        assert connection.account_id == account_id
        assert connection.api_key == api_key
    
    def test_activate_connection_verifies_uniqueness(self, database, connection_service):
        """
        Test that activate_connection verifies API key uniqueness before storing.
        
        This test verifies that the uniqueness check is working by activating
        multiple accounts and ensuring all get unique keys.
        
        Requirements: 3.4, 3.5
        """
        # Create multiple test accounts
        account_ids = []
        for i in range(5):
            account = create_test_account(
                email=f'test{i}@example.com',
                user_id=f'user_{i}'
            )
            account_ids.append(database.insert_account(account))
        
        # Activate all connections
        api_keys = []
        for account_id in account_ids:
            api_key = connection_service.activate_connection(account_id)
            api_keys.append(api_key)
        
        # Verify all API keys are unique
        assert len(api_keys) == len(set(api_keys)), "API keys are not unique"
    
    def test_deactivate_connection_removes_connection(self, database, connection_service):
        """
        Test that deactivate_connection removes the connection from the database.
        
        Requirements: 5.7
        """
        # Create and activate a test account
        account = create_test_account(email='test@example.com')
        account_id = database.insert_account(account)
        api_key = connection_service.activate_connection(account_id)
        
        # Verify connection exists
        assert database.get_connection_by_api_key(api_key) is not None
        
        # Deactivate connection
        result = connection_service.deactivate_connection(account_id)
        
        # Verify connection was removed
        assert result is True
        assert database.get_connection_by_api_key(api_key) is None
    
    def test_deactivate_connection_returns_false_for_nonexistent(self, database, connection_service):
        """
        Test that deactivate_connection returns False when no connection exists.
        
        Requirements: 5.7
        """
        # Try to deactivate a connection that doesn't exist
        result = connection_service.deactivate_connection(999)
        assert result is False
    
    def test_deactivate_connection_idempotent(self, database, connection_service):
        """
        Test that deactivating a connection twice returns False the second time.
        
        Requirements: 5.7
        """
        # Create and activate a test account
        account = create_test_account(email='test@example.com')
        account_id = database.insert_account(account)
        connection_service.activate_connection(account_id)
        
        # Deactivate once - should succeed
        result1 = connection_service.deactivate_connection(account_id)
        assert result1 is True
        
        # Deactivate again - should return False
        result2 = connection_service.deactivate_connection(account_id)
        assert result2 is False
    
    def test_validate_api_key_returns_correct_account_id(self, database, connection_service):
        """
        Test that validate_api_key returns the correct account ID for a valid key.
        
        Requirements: 5.2, 5.3
        """
        # Create and activate a test account
        account = create_test_account(email='test@example.com')
        account_id = database.insert_account(account)
        api_key = connection_service.activate_connection(account_id)
        
        # Validate the API key
        validated_account_id = connection_service.validate_api_key(api_key)
        
        # Verify correct account ID is returned
        assert validated_account_id == account_id
    
    def test_validate_api_key_returns_none_for_invalid_key(self, database, connection_service):
        """
        Test that validate_api_key returns None for an invalid API key.
        
        Requirements: 5.2, 5.3
        """
        # Validate a non-existent API key
        result = connection_service.validate_api_key('invalid_key_12345')
        
        # Verify None is returned
        assert result is None
    
    def test_validate_api_key_returns_none_after_deactivation(self, database, connection_service):
        """
        Test that validate_api_key returns None after connection is deactivated.
        
        Requirements: 5.2, 5.3, 5.7
        """
        # Create and activate a test account
        account = create_test_account(email='test@example.com')
        account_id = database.insert_account(account)
        api_key = connection_service.activate_connection(account_id)
        
        # Verify key is valid
        assert connection_service.validate_api_key(api_key) == account_id
        
        # Deactivate connection
        connection_service.deactivate_connection(account_id)
        
        # Verify key is no longer valid
        assert connection_service.validate_api_key(api_key) is None
    
    def test_is_connection_active_returns_false_initially(self, database, connection_service):
        """
        Test that is_connection_active returns False for an account without a connection.
        
        Requirements: 5.4
        """
        # Create a test account
        account = create_test_account(email='test@example.com')
        account_id = database.insert_account(account)
        
        # Check connection state
        assert connection_service.is_connection_active(account_id) is False
    
    def test_is_connection_active_returns_true_after_activation(self, database, connection_service):
        """
        Test that is_connection_active returns True after activating a connection.
        
        Requirements: 5.4
        """
        # Create and activate a test account
        account = create_test_account(email='test@example.com')
        account_id = database.insert_account(account)
        connection_service.activate_connection(account_id)
        
        # Check connection state
        assert connection_service.is_connection_active(account_id) is True
    
    def test_is_connection_active_returns_false_after_deactivation(self, database, connection_service):
        """
        Test that is_connection_active returns False after deactivating a connection.
        
        Requirements: 5.4, 5.7
        """
        # Create and activate a test account
        account = create_test_account(email='test@example.com')
        account_id = database.insert_account(account)
        connection_service.activate_connection(account_id)
        
        # Verify connection is active
        assert connection_service.is_connection_active(account_id) is True
        
        # Deactivate connection
        connection_service.deactivate_connection(account_id)
        
        # Verify connection is no longer active
        assert connection_service.is_connection_active(account_id) is False
    
    def test_get_active_connections_returns_empty_dict_initially(self, connection_service):
        """
        Test that get_active_connections returns an empty dict when no connections exist.
        
        Requirements: 5.3, 5.4
        """
        connections = connection_service.get_active_connections()
        assert isinstance(connections, dict)
        assert len(connections) == 0
    
    def test_get_active_connections_returns_all_connections(self, database, connection_service):
        """
        Test that get_active_connections returns all active connections.
        
        Requirements: 5.3, 5.4
        """
        # Create and activate multiple test accounts
        account_ids = []
        api_keys = []
        for i in range(3):
            account = create_test_account(
                email=f'test{i}@example.com',
                user_id=f'user_{i}'
            )
            account_id = database.insert_account(account)
            api_key = connection_service.activate_connection(account_id)
            account_ids.append(account_id)
            api_keys.append(api_key)
        
        # Get all active connections
        connections = connection_service.get_active_connections()
        
        # Verify all connections are returned
        assert len(connections) == 3
        for i, account_id in enumerate(account_ids):
            assert account_id in connections
            assert connections[account_id].account_id == account_id
            assert connections[account_id].api_key == api_keys[i]
    
    def test_get_active_connections_excludes_deactivated(self, database, connection_service):
        """
        Test that get_active_connections excludes deactivated connections.
        
        Requirements: 5.3, 5.4, 5.7
        """
        # Create and activate multiple test accounts
        account_ids = []
        for i in range(3):
            account = create_test_account(
                email=f'test{i}@example.com',
                user_id=f'user_{i}'
            )
            account_id = database.insert_account(account)
            connection_service.activate_connection(account_id)
            account_ids.append(account_id)
        
        # Deactivate one connection
        connection_service.deactivate_connection(account_ids[1])
        
        # Get all active connections
        connections = connection_service.get_active_connections()
        
        # Verify only 2 connections remain
        assert len(connections) == 2
        assert account_ids[0] in connections
        assert account_ids[1] not in connections  # Deactivated
        assert account_ids[2] in connections
