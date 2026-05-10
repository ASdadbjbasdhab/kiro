"""
Unit tests for Flask application factory.

Tests the create_app() function to ensure proper initialization of Flask
application, configuration loading, database setup, and service initialization.
"""

import os
import pytest
import tempfile
from unittest.mock import patch, MagicMock
from app import create_app
from services.encryption_service import EncryptionService


class TestAppFactory:
    """Test suite for Flask application factory."""
    
    def test_create_app_with_valid_config(self):
        """Test create_app() with valid environment configuration."""
        # Setup environment variables
        os.environ['SECRET_KEY'] = 'test-secret-key-12345'
        os.environ['ENCRYPTION_KEY'] = EncryptionService.generate_key().decode()
        os.environ['DATABASE_PATH'] = ':memory:'
        
        # Create app
        app = create_app()
        
        # Verify app is created
        assert app is not None
        assert app.name == 'app'
        
        # Verify configuration
        assert app.config['SECRET_KEY'] == 'test-secret-key-12345'
        assert app.config['DATABASE_PATH'] == ':memory:'
        assert app.config['MAX_CONTENT_LENGTH'] == 5 * 1024 * 1024  # 5MB
        assert app.config['PORT'] == 8000  # Default port
        
        # Verify services are initialized
        assert hasattr(app, 'db')
        assert hasattr(app, 'encryption_service')
        assert hasattr(app, 'account_service')
        assert hasattr(app, 'connection_service')
        
        # Verify database is initialized
        assert app.db is not None
    
    def test_create_app_with_custom_port(self):
        """Test create_app() with custom PORT environment variable."""
        # Setup environment variables
        os.environ['SECRET_KEY'] = 'test-secret-key-12345'
        os.environ['ENCRYPTION_KEY'] = EncryptionService.generate_key().decode()
        os.environ['PORT'] = '5000'
        os.environ['DATABASE_PATH'] = ':memory:'
        
        try:
            # Create app
            app = create_app()
            
            # Verify custom port
            assert app.config['PORT'] == 5000
            
        finally:
            del os.environ['PORT']
    
    def test_create_app_missing_secret_key(self):
        """Test create_app() raises ValueError when SECRET_KEY is missing."""
        # Remove SECRET_KEY from environment
        if 'SECRET_KEY' in os.environ:
            del os.environ['SECRET_KEY']
        
        os.environ['ENCRYPTION_KEY'] = EncryptionService.generate_key().decode()
        
        # Verify ValueError is raised
        with pytest.raises(ValueError, match="SECRET_KEY environment variable is required"):
            create_app()
    
    def test_create_app_generates_encryption_key_if_missing(self):
        """Test create_app() generates ENCRYPTION_KEY if not present (Requirements 10.5)."""
        # Setup SECRET_KEY but remove ENCRYPTION_KEY
        os.environ['SECRET_KEY'] = 'test-secret-key-12345'
        os.environ['DATABASE_PATH'] = ':memory:'
        
        if 'ENCRYPTION_KEY' in os.environ:
            del os.environ['ENCRYPTION_KEY']
        
        # Create app - should succeed with auto-generated key
        app = create_app()
        
        # Verify app is created successfully
        assert app is not None
        
        # Verify encryption key was generated and is valid
        assert app.config['ENCRYPTION_KEY'] is not None
        assert isinstance(app.config['ENCRYPTION_KEY'], bytes)
        assert len(app.config['ENCRYPTION_KEY']) == 44  # Fernet key length
        
        # Verify encryption service is functional with generated key
        plaintext = "test data"
        ciphertext = app.encryption_service.encrypt(plaintext)
        decrypted = app.encryption_service.decrypt(ciphertext)
        assert decrypted == plaintext
    
    def test_create_app_warns_when_regenerating_key_with_existing_db(self, caplog):
        """Test create_app() logs warning when regenerating key with existing database."""
        import logging
        
        # Create a temporary database file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.db', delete=False) as tmp_db:
            tmp_db_path = tmp_db.name
        
        try:
            # Setup environment variables
            os.environ['SECRET_KEY'] = 'test-secret-key-12345'
            os.environ['DATABASE_PATH'] = tmp_db_path
            
            if 'ENCRYPTION_KEY' in os.environ:
                del os.environ['ENCRYPTION_KEY']
            
            # Create app with caplog to capture warnings
            with caplog.at_level(logging.WARNING):
                app = create_app()
            
            # Verify warning was logged about existing data being unrecoverable
            warning_messages = [record.message for record in caplog.records if record.levelname == 'WARNING']
            assert any('Existing encrypted data will be unrecoverable' in msg for msg in warning_messages)
            assert any('ENCRYPTION_KEY environment variable to persist this key' in msg for msg in warning_messages)
            
            # Verify app still created successfully
            assert app is not None
            
        finally:
            # Cleanup
            if 'app' in locals() and hasattr(app, 'db') and app.db is not None:
                app.db.close()
            if os.path.exists(tmp_db_path):
                os.unlink(tmp_db_path)
    
    def test_create_app_default_database_path(self):
        """Test create_app() uses default database path when not specified."""
        # Setup environment variables without DATABASE_PATH
        os.environ['SECRET_KEY'] = 'test-secret-key-12345'
        os.environ['ENCRYPTION_KEY'] = EncryptionService.generate_key().decode()
        
        if 'DATABASE_PATH' in os.environ:
            del os.environ['DATABASE_PATH']
        
        try:
            # Create app
            app = create_app()
            
            # Verify default database path
            assert app.config['DATABASE_PATH'] == 'accounts.db'
            
        finally:
            # Close database connection before cleanup
            if 'app' in locals() and hasattr(app, 'db') and app.db is not None:
                app.db.close()
            # Cleanup default database file if created
            if os.path.exists('accounts.db'):
                os.unlink('accounts.db')
    
    def test_create_app_max_content_length(self):
        """Test create_app() sets MAX_CONTENT_LENGTH to 5MB (Requirements 1.2)."""
        # Setup environment variables
        os.environ['SECRET_KEY'] = 'test-secret-key-12345'
        os.environ['ENCRYPTION_KEY'] = EncryptionService.generate_key().decode()
        os.environ['DATABASE_PATH'] = ':memory:'
        
        # Create app
        app = create_app()
        
        # Verify MAX_CONTENT_LENGTH is 5MB
        assert app.config['MAX_CONTENT_LENGTH'] == 5 * 1024 * 1024
    
    def test_create_app_initializes_database_schema(self):
        """Test create_app() initializes database schema (Requirements 2.6)."""
        # Setup environment variables
        os.environ['SECRET_KEY'] = 'test-secret-key-12345'
        os.environ['ENCRYPTION_KEY'] = EncryptionService.generate_key().decode()
        os.environ['DATABASE_PATH'] = ':memory:'
        
        # Create app
        app = create_app()
        
        # Verify database schema is initialized by checking tables exist
        cursor = app.db.connection.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]
        
        assert 'accounts' in tables
        assert 'active_connections' in tables
    
    def test_create_app_services_are_functional(self):
        """Test that initialized services are functional."""
        # Setup environment variables
        os.environ['SECRET_KEY'] = 'test-secret-key-12345'
        encryption_key = EncryptionService.generate_key()
        os.environ['ENCRYPTION_KEY'] = encryption_key.decode()
        os.environ['DATABASE_PATH'] = ':memory:'
        
        # Create app
        app = create_app()
        
        # Test encryption service
        plaintext = "test data"
        ciphertext = app.encryption_service.encrypt(plaintext)
        decrypted = app.encryption_service.decrypt(ciphertext)
        assert decrypted == plaintext
        
        # Test connection service
        api_key = app.connection_service.generate_api_key()
        assert len(api_key) >= 32
        
        # Test account service
        accounts = app.account_service.get_all_accounts()
        assert isinstance(accounts, list)
    
    def test_create_app_with_encryption_key_as_bytes(self):
        """Test create_app() handles ENCRYPTION_KEY as bytes (Requirements 8.6)."""
        # Setup environment variables with encryption key as bytes
        os.environ['SECRET_KEY'] = 'test-secret-key-12345'
        encryption_key_bytes = EncryptionService.generate_key()
        # Store as string (simulating environment variable)
        os.environ['ENCRYPTION_KEY'] = encryption_key_bytes.decode()
        os.environ['DATABASE_PATH'] = ':memory:'
        
        # Create app
        app = create_app()
        
        # Verify encryption key is stored as bytes in config
        assert isinstance(app.config['ENCRYPTION_KEY'], bytes)
        
        # Verify encryption service works
        plaintext = "test data"
        ciphertext = app.encryption_service.encrypt(plaintext)
        decrypted = app.encryption_service.decrypt(ciphertext)
        assert decrypted == plaintext
    
    def test_create_app_with_all_environment_variables(self):
        """Test create_app() loads all configuration from environment (Requirements 8.6)."""
        # Setup all environment variables
        os.environ['SECRET_KEY'] = 'test-secret-key-12345'
        os.environ['ENCRYPTION_KEY'] = EncryptionService.generate_key().decode()
        os.environ['DATABASE_PATH'] = ':memory:'
        os.environ['PORT'] = '9000'
        
        try:
            # Create app
            app = create_app()
            
            # Verify all configuration loaded correctly
            assert app.config['SECRET_KEY'] == 'test-secret-key-12345'
            assert app.config['DATABASE_PATH'] == ':memory:'
            assert app.config['PORT'] == 9000
            assert app.config['ENCRYPTION_KEY'] is not None
            assert app.config['MAX_CONTENT_LENGTH'] == 5 * 1024 * 1024
            
        finally:
            del os.environ['PORT']
    
    def test_create_app_default_port_when_not_set(self):
        """Test create_app() uses default port 8000 when PORT not set (Requirements 8.4)."""
        # Setup environment variables without PORT
        os.environ['SECRET_KEY'] = 'test-secret-key-12345'
        os.environ['ENCRYPTION_KEY'] = EncryptionService.generate_key().decode()
        os.environ['DATABASE_PATH'] = ':memory:'
        
        # Ensure PORT is not set
        if 'PORT' in os.environ:
            del os.environ['PORT']
        
        # Create app
        app = create_app()
        
        # Verify default port is 8000
        assert app.config['PORT'] == 8000
    
    def test_create_app_database_initialization_failure(self):
        """Test create_app() raises exception when database initialization fails (Requirements 8.6)."""
        # Setup environment variables
        os.environ['SECRET_KEY'] = 'test-secret-key-12345'
        os.environ['ENCRYPTION_KEY'] = EncryptionService.generate_key().decode()
        os.environ['DATABASE_PATH'] = ':memory:'
        
        # Mock Database to raise exception during initialization
        with patch('app.Database') as mock_db:
            mock_db.return_value.initialize_schema.side_effect = Exception("Database error")
            
            # Verify exception is raised
            with pytest.raises(Exception, match="Database error"):
                create_app()
    
    def test_create_app_encryption_service_initialization_failure(self):
        """Test create_app() raises exception when encryption service initialization fails (Requirements 8.6)."""
        # Setup environment variables
        os.environ['SECRET_KEY'] = 'test-secret-key-12345'
        os.environ['ENCRYPTION_KEY'] = 'invalid-key'  # Invalid encryption key
        os.environ['DATABASE_PATH'] = ':memory:'
        
        # Verify exception is raised
        with pytest.raises(Exception):
            create_app()
    
    def test_create_app_account_service_initialization_failure(self):
        """Test create_app() raises exception when account service initialization fails (Requirements 8.6)."""
        # Setup environment variables
        os.environ['SECRET_KEY'] = 'test-secret-key-12345'
        os.environ['ENCRYPTION_KEY'] = EncryptionService.generate_key().decode()
        os.environ['DATABASE_PATH'] = ':memory:'
        
        # Mock AccountService to raise exception during initialization
        with patch('app.AccountService') as mock_service:
            mock_service.side_effect = Exception("Account service error")
            
            # Verify exception is raised
            with pytest.raises(Exception, match="Account service error"):
                create_app()
    
    def test_create_app_connection_service_initialization_failure(self):
        """Test create_app() raises exception when connection service initialization fails (Requirements 8.6)."""
        # Setup environment variables
        os.environ['SECRET_KEY'] = 'test-secret-key-12345'
        os.environ['ENCRYPTION_KEY'] = EncryptionService.generate_key().decode()
        os.environ['DATABASE_PATH'] = ':memory:'
        
        # Mock ConnectionService to raise exception during initialization
        with patch('app.ConnectionService') as mock_service:
            mock_service.side_effect = Exception("Connection service error")
            
            # Verify exception is raised
            with pytest.raises(Exception, match="Connection service error"):
                create_app()
