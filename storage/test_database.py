"""
Unit tests for the Database class.

Tests database connection management, schema initialization, and index creation.
"""

import sqlite3
import tempfile
import os
import pytest
from storage.database import Database
from storage.models import Account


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


def test_database_init():
    """Test database initialization with a file path."""
    with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
        db_path = tmp.name
    
    try:
        db = Database(db_path)
        assert db.db_path == db_path
        db.close()
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)


def test_database_connection():
    """Test database connection is created and reused."""
    db = Database(':memory:')
    
    # First access creates connection
    conn1 = db.connection
    assert conn1 is not None
    assert isinstance(conn1, sqlite3.Connection)
    
    # Second access returns same connection
    conn2 = db.connection
    assert conn1 is conn2
    
    db.close()


def test_initialize_schema_creates_accounts_table():
    """Test that initialize_schema creates the accounts table."""
    db = Database(':memory:')
    db.initialize_schema()
    
    cursor = db.connection.cursor()
    cursor.execute("""
        SELECT name FROM sqlite_master 
        WHERE type='table' AND name='accounts'
    """)
    result = cursor.fetchone()
    
    assert result is not None
    assert result[0] == 'accounts'
    
    db.close()


def test_initialize_schema_creates_active_connections_table():
    """Test that initialize_schema creates the active_connections table."""
    db = Database(':memory:')
    db.initialize_schema()
    
    cursor = db.connection.cursor()
    cursor.execute("""
        SELECT name FROM sqlite_master 
        WHERE type='table' AND name='active_connections'
    """)
    result = cursor.fetchone()
    
    assert result is not None
    assert result[0] == 'active_connections'
    
    db.close()


def test_initialize_schema_creates_api_key_index():
    """Test that initialize_schema creates index on api_key column."""
    db = Database(':memory:')
    db.initialize_schema()
    
    cursor = db.connection.cursor()
    cursor.execute("""
        SELECT name FROM sqlite_master 
        WHERE type='index' AND name='idx_api_key'
    """)
    result = cursor.fetchone()
    
    assert result is not None
    assert result[0] == 'idx_api_key'
    
    db.close()


def test_initialize_schema_creates_account_id_index():
    """Test that initialize_schema creates index on account_id column."""
    db = Database(':memory:')
    db.initialize_schema()
    
    cursor = db.connection.cursor()
    cursor.execute("""
        SELECT name FROM sqlite_master 
        WHERE type='index' AND name='idx_account_id'
    """)
    result = cursor.fetchone()
    
    assert result is not None
    assert result[0] == 'idx_account_id'
    
    db.close()


def test_initialize_schema_idempotent():
    """Test that initialize_schema can be called multiple times safely."""
    db = Database(':memory:')
    
    # Call initialize_schema twice
    db.initialize_schema()
    db.initialize_schema()
    
    # Verify tables still exist and are not duplicated
    cursor = db.connection.cursor()
    cursor.execute("""
        SELECT COUNT(*) FROM sqlite_master 
        WHERE type='table' AND name IN ('accounts', 'active_connections')
    """)
    result = cursor.fetchone()
    
    assert result[0] == 2  # Exactly 2 tables
    
    db.close()


def test_accounts_table_schema():
    """Test that accounts table has correct columns."""
    db = Database(':memory:')
    db.initialize_schema()
    
    cursor = db.connection.cursor()
    cursor.execute("PRAGMA table_info(accounts)")
    columns = {row[1]: row[2] for row in cursor.fetchall()}
    
    assert 'id' in columns
    assert 'email' in columns
    assert 'user_id' in columns
    assert 'access_token' in columns
    assert 'refresh_token' in columns
    assert 'plan_name' in columns
    assert 'plan_tier' in columns
    assert 'credits_total' in columns
    assert 'credits_used' in columns
    assert 'bonus_total' in columns
    assert 'bonus_used' in columns
    assert 'metadata' in columns
    assert 'created_at' in columns
    assert 'updated_at' in columns
    
    db.close()


def test_active_connections_table_schema():
    """Test that active_connections table has correct columns."""
    db = Database(':memory:')
    db.initialize_schema()
    
    cursor = db.connection.cursor()
    cursor.execute("PRAGMA table_info(active_connections)")
    columns = {row[1]: row[2] for row in cursor.fetchall()}
    
    assert 'id' in columns
    assert 'account_id' in columns
    assert 'api_key' in columns
    assert 'created_at' in columns
    
    db.close()


def test_context_manager():
    """Test database can be used as context manager."""
    with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
        db_path = tmp.name
    
    try:
        with Database(db_path) as db:
            db.initialize_schema()
            assert db.connection is not None
        
        # Connection should be closed after context exit
        # Verify by trying to use it (should create new connection)
        db2 = Database(db_path)
        assert db2.connection is not None
        db2.close()
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)


def test_close_connection():
    """Test that close() properly closes the database connection."""
    db = Database(':memory:')
    
    # Access connection to create it
    conn = db.connection
    assert conn is not None
    
    # Close connection
    db.close()
    
    # Connection should be None after close
    assert db._connection is None
    
    # Accessing connection again should create new one
    new_conn = db.connection
    assert new_conn is not None
    assert new_conn is not conn  # Different connection object
    
    db.close()



# Account CRUD operation tests

def test_insert_account():
    """Test inserting an account returns a valid ID."""
    db = Database(':memory:')
    db.initialize_schema()
    
    account = create_test_account(
        email='user@example.com',
        metadata='{"key": "value"}'
    )
    
    account_id = db.insert_account(account)
    
    assert account_id is not None
    assert account_id > 0
    
    db.close()


def test_insert_account_without_metadata():
    """Test inserting an account without metadata."""
    db = Database(':memory:')
    db.initialize_schema()
    
    account = create_test_account(email='user@example.com')
    
    account_id = db.insert_account(account)
    
    assert account_id is not None
    assert account_id > 0
    
    db.close()


def test_get_all_accounts_empty():
    """Test get_all_accounts returns empty list when no accounts exist."""
    db = Database(':memory:')
    db.initialize_schema()
    
    accounts = db.get_all_accounts()
    
    assert accounts == []
    
    db.close()


def test_get_all_accounts_returns_inserted_accounts():
    """Test get_all_accounts returns all inserted accounts."""
    db = Database(':memory:')
    db.initialize_schema()
    
    # Insert multiple accounts
    account1 = create_test_account(
        email='user1@example.com',
        user_id='user_1'
    )
    account2 = create_test_account(
        email='user2@example.com',
        user_id='user_2',
        plan_name='KIRO PRO'
    )
    
    id1 = db.insert_account(account1)
    id2 = db.insert_account(account2)
    
    accounts = db.get_all_accounts()
    
    assert len(accounts) == 2
    
    # Verify both accounts are present
    emails = {acc.email for acc in accounts}
    assert 'user1@example.com' in emails
    assert 'user2@example.com' in emails
    
    # Verify plan names
    plan_names = {acc.email: acc.plan_name for acc in accounts}
    assert plan_names['user1@example.com'] == 'KIRO FREE'
    assert plan_names['user2@example.com'] == 'KIRO PRO'
    
    db.close()


def test_get_account_by_id():
    """Test retrieving a specific account by ID."""
    db = Database(':memory:')
    db.initialize_schema()
    
    account = create_test_account(
        email='user@example.com',
        user_id='user_123',
        plan_name='KIRO ENTERPRISE',
        metadata='{"plan": "business"}'
    )
    
    account_id = db.insert_account(account)
    retrieved = db.get_account(account_id)
    
    assert retrieved is not None
    assert retrieved.id == account_id
    assert retrieved.email == 'user@example.com'
    assert retrieved.user_id == 'user_123'
    assert retrieved.access_token == 'encrypted_access_token'
    assert retrieved.refresh_token == 'encrypted_refresh_token'
    assert retrieved.plan_name == 'KIRO ENTERPRISE'
    assert retrieved.metadata == '{"plan": "business"}'
    assert retrieved.created_at is not None
    assert retrieved.updated_at is not None
    
    db.close()


def test_get_account_nonexistent():
    """Test get_account returns None for non-existent ID."""
    db = Database(':memory:')
    db.initialize_schema()
    
    retrieved = db.get_account(999)
    
    assert retrieved is None
    
    db.close()


def test_delete_account():
    """Test deleting an account removes it from database."""
    db = Database(':memory:')
    db.initialize_schema()
    
    account = create_test_account(email='user@example.com')
    
    account_id = db.insert_account(account)
    
    # Verify account exists
    assert db.get_account(account_id) is not None
    
    # Delete account
    result = db.delete_account(account_id)
    
    assert result is True
    assert db.get_account(account_id) is None
    
    db.close()


def test_delete_account_nonexistent():
    """Test deleting non-existent account returns False."""
    db = Database(':memory:')
    db.initialize_schema()
    
    result = db.delete_account(999)
    
    assert result is False
    
    db.close()


def test_insert_account_uses_parameterized_query():
    """Test that insert_account uses parameterized queries (SQL injection prevention)."""
    db = Database(':memory:')
    db.initialize_schema()
    
    # Try to inject SQL through email field
    account = create_test_account(
        email="'; DROP TABLE accounts; --",
        user_id='user_123'
    )
    
    account_id = db.insert_account(account)
    
    # If parameterized queries are used, the table should still exist
    cursor = db.connection.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='accounts'")
    result = cursor.fetchone()
    
    assert result is not None  # Table still exists
    
    # And the account should be retrievable with the literal string
    retrieved = db.get_account(account_id)
    assert retrieved.email == "'; DROP TABLE accounts; --"
    
    db.close()


def test_get_all_accounts_preserves_all_fields():
    """Test that get_all_accounts preserves all account fields."""
    db = Database(':memory:')
    db.initialize_schema()
    
    account = create_test_account(
        email='test@example.com',
        user_id='test_user_456',
        plan_name='KIRO PRO',
        credits_total=100.0,
        credits_used=25.5,
        metadata='{"extra": "data"}'
    )
    
    account_id = db.insert_account(account)
    accounts = db.get_all_accounts()
    
    assert len(accounts) == 1
    retrieved = accounts[0]
    
    assert retrieved.id == account_id
    assert retrieved.email == 'test@example.com'
    assert retrieved.user_id == 'test_user_456'
    assert retrieved.access_token == 'encrypted_access_token'
    assert retrieved.refresh_token == 'encrypted_refresh_token'
    assert retrieved.plan_name == 'KIRO PRO'
    assert retrieved.credits_total == 100.0
    assert retrieved.credits_used == 25.5
    assert retrieved.metadata == '{"extra": "data"}'
    assert retrieved.created_at is not None
    assert retrieved.updated_at is not None
    
    db.close()


# Connection state operation tests

def test_insert_connection():
    """Test inserting a connection returns a valid ID."""
    db = Database(':memory:')
    db.initialize_schema()
    
    # First create an account
    account = create_test_account(email='user@example.com')
    account_id = db.insert_account(account)
    
    # Insert connection
    connection_id = db.insert_connection(account_id, 'test_api_key_12345678901234567890')
    
    assert connection_id is not None
    assert connection_id > 0
    
    db.close()


def test_delete_connection():
    """Test deleting a connection removes it from database."""
    db = Database(':memory:')
    db.initialize_schema()
    
    # Create account and connection
    account = create_test_account(email='user@example.com')
    account_id = db.insert_account(account)
    db.insert_connection(account_id, 'test_api_key_12345678901234567890')
    
    # Verify connection exists
    conn = db.get_connection_by_api_key('test_api_key_12345678901234567890')
    assert conn is not None
    
    # Delete connection
    result = db.delete_connection(account_id)
    
    assert result is True
    assert db.get_connection_by_api_key('test_api_key_12345678901234567890') is None
    
    db.close()


def test_delete_connection_nonexistent():
    """Test deleting non-existent connection returns False."""
    db = Database(':memory:')
    db.initialize_schema()
    
    result = db.delete_connection(999)
    
    assert result is False
    
    db.close()


def test_get_connection_by_api_key():
    """Test retrieving a connection by API key."""
    db = Database(':memory:')
    db.initialize_schema()
    
    # Create account and connection
    account = create_test_account(email='user@example.com')
    account_id = db.insert_account(account)
    api_key = 'test_api_key_abcdefghijklmnopqrstuvwxyz123456'
    db.insert_connection(account_id, api_key)
    
    # Retrieve connection
    conn = db.get_connection_by_api_key(api_key)
    
    assert conn is not None
    assert conn.account_id == account_id
    assert conn.api_key == api_key
    assert conn.id is not None
    assert conn.created_at is not None
    
    db.close()


def test_get_connection_by_api_key_nonexistent():
    """Test get_connection_by_api_key returns None for non-existent key."""
    db = Database(':memory:')
    db.initialize_schema()
    
    conn = db.get_connection_by_api_key('nonexistent_key')
    
    assert conn is None
    
    db.close()


def test_get_all_connections_empty():
    """Test get_all_connections returns empty list when no connections exist."""
    db = Database(':memory:')
    db.initialize_schema()
    
    connections = db.get_all_connections()
    
    assert connections == []
    
    db.close()


def test_get_all_connections_returns_all():
    """Test get_all_connections returns all active connections."""
    db = Database(':memory:')
    db.initialize_schema()
    
    # Create multiple accounts and connections
    account1 = create_test_account(
        email='user1@example.com',
        user_id='user_1'
    )
    account2 = create_test_account(
        email='user2@example.com',
        user_id='user_2'
    )
    
    id1 = db.insert_account(account1)
    id2 = db.insert_account(account2)
    
    api_key1 = 'api_key_1_abcdefghijklmnopqrstuvwxyz'
    api_key2 = 'api_key_2_abcdefghijklmnopqrstuvwxyz'
    
    db.insert_connection(id1, api_key1)
    db.insert_connection(id2, api_key2)
    
    # Get all connections
    connections = db.get_all_connections()
    
    assert len(connections) == 2
    
    # Verify both connections are present
    api_keys = {conn.api_key for conn in connections}
    assert api_key1 in api_keys
    assert api_key2 in api_keys
    
    # Verify account IDs
    account_ids = {conn.api_key: conn.account_id for conn in connections}
    assert account_ids[api_key1] == id1
    assert account_ids[api_key2] == id2
    
    db.close()


def test_connection_cascade_delete():
    """Test that deleting an account also deletes its connections (CASCADE)."""
    db = Database(':memory:')
    db.initialize_schema()
    
    # Create account and connection
    account = create_test_account(email='user@example.com')
    account_id = db.insert_account(account)
    api_key = 'test_api_key_12345678901234567890'
    db.insert_connection(account_id, api_key)
    
    # Verify connection exists
    assert db.get_connection_by_api_key(api_key) is not None
    
    # Delete account
    db.delete_account(account_id)
    
    # Connection should also be deleted due to CASCADE
    assert db.get_connection_by_api_key(api_key) is None
    
    db.close()


def test_api_key_uniqueness_constraint():
    """Test that duplicate API keys are rejected by UNIQUE constraint."""
    db = Database(':memory:')
    db.initialize_schema()
    
    # Create two accounts
    account1 = create_test_account(
        email='user1@example.com',
        user_id='user_1'
    )
    account2 = create_test_account(
        email='user2@example.com',
        user_id='user_2'
    )
    
    id1 = db.insert_account(account1)
    id2 = db.insert_account(account2)
    
    # Insert connection with first account
    api_key = 'duplicate_api_key_12345678901234567890'
    db.insert_connection(id1, api_key)
    
    # Try to insert connection with same API key for second account
    with pytest.raises(sqlite3.IntegrityError):
        db.insert_connection(id2, api_key)
    
    db.close()


def test_insert_connection_uses_parameterized_query():
    """Test that insert_connection uses parameterized queries (SQL injection prevention)."""
    db = Database(':memory:')
    db.initialize_schema()
    
    # Create account
    account = create_test_account(email='user@example.com')
    account_id = db.insert_account(account)
    
    # Try to inject SQL through api_key field
    malicious_key = "'; DROP TABLE active_connections; --"
    
    connection_id = db.insert_connection(account_id, malicious_key)
    
    # If parameterized queries are used, the table should still exist
    cursor = db.connection.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='active_connections'")
    result = cursor.fetchone()
    
    assert result is not None  # Table still exists
    
    # And the connection should be retrievable with the literal string
    retrieved = db.get_connection_by_api_key(malicious_key)
    assert retrieved is not None
    assert retrieved.api_key == malicious_key
    
    db.close()
