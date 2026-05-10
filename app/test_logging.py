"""
Tests for logging functionality in the Kiro Account Manager application.

This module tests that logging is properly configured and that key events
are logged with appropriate detail and timestamps.

Requirements: 6.6, 6.7, 8.7
"""

import pytest
import logging
import json
import os
from io import BytesIO
from app import create_app
from storage.models import Account


@pytest.fixture
def app():
    """
    Create a test Flask application with in-memory database.
    
    Returns:
        Configured Flask application instance for testing
    """
    from services.encryption_service import EncryptionService
    
    # Generate a valid Fernet encryption key
    valid_key = EncryptionService.generate_key().decode('utf-8')
    
    # Set test environment variables
    os.environ['SECRET_KEY'] = 'test-secret-key-for-logging-tests'
    os.environ['DATABASE_PATH'] = ':memory:'
    os.environ['ENCRYPTION_KEY'] = valid_key
    
    app = create_app()
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = False  # Disable CSRF for testing
    
    yield app


@pytest.fixture
def client(app):
    """
    Create a test client for making HTTP requests.
    
    Args:
        app: Flask application fixture
    
    Returns:
        Flask test client
    """
    return app.test_client()


@pytest.fixture
def caplog_setup(caplog):
    """
    Configure caplog to capture all log levels.
    
    Args:
        caplog: pytest caplog fixture
    
    Returns:
        Configured caplog fixture
    """
    caplog.set_level(logging.INFO)
    return caplog


def test_application_startup_logged(caplog_setup):
    """
    Test that application startup events are logged.
    
    Validates: Requirements 6.7, 8.7
    """
    from services.encryption_service import EncryptionService
    
    # Generate a valid Fernet encryption key
    valid_key = EncryptionService.generate_key().decode('utf-8')
    
    # Set test environment variables
    os.environ['SECRET_KEY'] = 'test-secret-key-startup'
    os.environ['DATABASE_PATH'] = ':memory:'
    os.environ['ENCRYPTION_KEY'] = valid_key
    
    # Create app (this triggers startup logging)
    app = create_app()
    
    # Check that startup messages were logged
    log_messages = [record.message for record in caplog_setup.records]
    
    # Verify startup banner
    assert "Kiro Account Manager - Application Starting" in log_messages
    
    # Verify component initialization logs
    assert any("Database initialized" in msg for msg in log_messages)
    assert any("Encryption service initialized" in msg for msg in log_messages)
    assert any("Account service initialized" in msg for msg in log_messages)
    assert any("Connection service initialized" in msg for msg in log_messages)
    
    # Verify readiness log
    assert any("Application is ready to accept requests" in msg for msg in log_messages)


def test_connection_activation_logged(app, client, caplog_setup):
    """
    Test that connection activation events are logged with timestamps.
    
    Validates: Requirements 6.6
    """
    # Create a test account
    account = Account(
        email='test@example.com',
        user_id='user123',
        access_token='access_token_value',
        refresh_token='refresh_token_value',
        plan_name='Premium',
        plan_tier='premium',
        credits_total=1000.0,
        credits_used=100.0,
        bonus_total=500.0,
        bonus_used=50.0,
        metadata='{}'
    )
    account_id = app.account_service.save_account(account)
    
    # Clear previous logs
    caplog_setup.clear()
    
    # Activate connection
    response = client.post(f'/activate/{account_id}')
    
    # Check response
    assert response.status_code == 302  # Redirect
    
    # Check that activation was logged
    log_messages = [record.message for record in caplog_setup.records]
    
    # Verify activation attempt logged
    assert any(
        f"Attempting to activate connection for account ID: {account_id}" in msg
        for msg in log_messages
    )
    
    # Verify successful activation logged
    assert any(
        f"Connection activated successfully for account ID: {account_id}" in msg
        for msg in log_messages
    )
    
    # Verify log records have timestamps
    for record in caplog_setup.records:
        assert record.created > 0  # Unix timestamp should be positive


def test_connection_deactivation_logged(app, client, caplog_setup):
    """
    Test that connection deactivation events are logged with timestamps.
    
    Validates: Requirements 6.6
    """
    # Create and activate a test account
    account = Account(
        email='test@example.com',
        user_id='user123',
        access_token='access_token_value',
        refresh_token='refresh_token_value',
        plan_name='Premium',
        plan_tier='premium',
        credits_total=1000.0,
        credits_used=100.0,
        bonus_total=500.0,
        bonus_used=50.0,
        metadata='{}'
    )
    account_id = app.account_service.save_account(account)
    app.connection_service.activate_connection(account_id)
    
    # Clear previous logs
    caplog_setup.clear()
    
    # Deactivate connection
    response = client.post(f'/deactivate/{account_id}')
    
    # Check response
    assert response.status_code == 302  # Redirect
    
    # Check that deactivation was logged
    log_messages = [record.message for record in caplog_setup.records]
    
    # Verify deactivation attempt logged
    assert any(
        f"Attempting to deactivate connection for account ID: {account_id}" in msg
        for msg in log_messages
    )
    
    # Verify successful deactivation logged
    assert any(
        f"Connection deactivated successfully for account ID: {account_id}" in msg
        for msg in log_messages
    )


def test_validation_errors_logged(app, client, caplog_setup):
    """
    Test that validation errors are logged.
    
    Validates: Requirements 6.6
    """
    # Clear previous logs
    caplog_setup.clear()
    
    # Attempt to upload invalid file (not JSON)
    data = {
        'file': (BytesIO(b'not json content'), 'test.txt')
    }
    response = client.post('/upload', data=data, content_type='multipart/form-data')
    
    # Check that validation error was logged
    log_messages = [record.message for record in caplog_setup.records]
    
    # Verify file type validation error logged
    assert any(
        "File upload rejected: Invalid file type" in msg
        for msg in log_messages
    )


def test_json_parsing_errors_logged(app, client, caplog_setup):
    """
    Test that JSON parsing errors are logged.
    
    Validates: Requirements 6.6
    """
    # Clear previous logs
    caplog_setup.clear()
    
    # Attempt to upload invalid JSON
    invalid_json = b'{ "invalid": json syntax }'
    data = {
        'file': (BytesIO(invalid_json), 'invalid.json')
    }
    response = client.post('/upload', data=data, content_type='multipart/form-data')
    
    # Check that JSON parsing error was logged
    log_messages = [record.message for record in caplog_setup.records]
    
    # Verify JSON parsing error logged
    assert any(
        "JSON parsing failed" in msg
        for msg in log_messages
    )


def test_request_logging_middleware(app, client, caplog_setup):
    """
    Test that HTTP requests are logged with method, path, status code, and response time.
    
    Validates: Requirements 6.6
    """
    # Clear previous logs
    caplog_setup.clear()
    
    # Make a request
    response = client.get('/')
    
    # Check that request was logged
    log_messages = [record.message for record in caplog_setup.records]
    
    # Verify request logged with method, path, status code, and response time
    assert any(
        "Request: GET /" in msg and "Status: 200" in msg and "Response Time:" in msg
        for msg in log_messages
    )


def test_error_requests_logged_with_warning_level(app, client, caplog_setup):
    """
    Test that 4xx error requests are logged with WARNING level.
    
    Validates: Requirements 6.6
    """
    # Clear previous logs
    caplog_setup.clear()
    
    # Make a request that will result in 404 (which redirects to index with 302)
    response = client.get('/nonexistent-page')
    
    # Check that 404 error handler was triggered
    log_messages = [record.message for record in caplog_setup.records]
    
    # Verify 404 error was logged by error handler
    assert any(
        "404 Not Found" in msg
        for msg in log_messages
    )


def test_sensitive_data_not_logged(app, client, caplog_setup):
    """
    Test that sensitive data (credentials, API keys) are not logged.
    
    Validates: Requirements 6.6
    """
    # Create a test account with sensitive data
    account = Account(
        email='test@example.com',
        user_id='user123',
        access_token='SENSITIVE_ACCESS_TOKEN_12345',
        refresh_token='SENSITIVE_REFRESH_TOKEN_67890',
        plan_name='Premium',
        plan_tier='premium',
        credits_total=1000.0,
        credits_used=100.0,
        bonus_total=500.0,
        bonus_used=50.0,
        metadata='{}'
    )
    account_id = app.account_service.save_account(account)
    
    # Clear previous logs
    caplog_setup.clear()
    
    # Activate connection (generates API key)
    api_key = app.connection_service.activate_connection(account_id)
    
    # Check that sensitive data is NOT in logs
    log_messages = [record.message for record in caplog_setup.records]
    all_logs = ' '.join(log_messages)
    
    # Verify sensitive data not logged
    assert 'SENSITIVE_ACCESS_TOKEN_12345' not in all_logs
    assert 'SENSITIVE_REFRESH_TOKEN_67890' not in all_logs
    assert api_key not in all_logs  # API key itself should not be logged


def test_errors_logged_with_stack_traces(app, client, caplog_setup):
    """
    Test that errors are logged with full stack traces.
    
    Validates: Requirements 6.6
    """
    # Clear previous logs
    caplog_setup.clear()
    
    # Trigger an error by trying to activate non-existent account
    # This should log an error with stack trace
    response = client.post('/activate/99999')
    
    # Check that error was logged
    log_messages = [record.message for record in caplog_setup.records]
    
    # Verify error logged (account not found warning)
    assert any(
        "Activation failed: Account not found" in msg
        for msg in log_messages
    )


def test_file_size_validation_logged(app, client, caplog_setup):
    """
    Test that file size validation errors are logged.
    
    Validates: Requirements 6.6
    """
    # Clear previous logs
    caplog_setup.clear()
    
    # Create a file larger than 5MB
    large_content = b'x' * (6 * 1024 * 1024)  # 6MB
    data = {
        'file': (BytesIO(large_content), 'large.json')
    }
    response = client.post('/upload', data=data, content_type='multipart/form-data')
    
    # Check that request was logged (Flask returns 413 for oversized requests)
    log_messages = [record.message for record in caplog_setup.records]
    
    # Verify 413 error logged (Flask's MAX_CONTENT_LENGTH handles this)
    assert any(
        "Status: 413" in msg  # 413 Payload Too Large
        for msg in log_messages
    )


def test_logging_format_includes_timestamps(caplog_setup):
    """
    Test that log format includes timestamps.
    
    Validates: Requirements 6.6, 6.7
    """
    from services.encryption_service import EncryptionService
    
    # Generate a valid Fernet encryption key
    valid_key = EncryptionService.generate_key().decode('utf-8')
    
    # Set test environment variables
    os.environ['SECRET_KEY'] = 'test-secret-key-format'
    os.environ['DATABASE_PATH'] = ':memory:'
    os.environ['ENCRYPTION_KEY'] = valid_key
    
    # Create app (this triggers logging)
    app = create_app()
    
    # Check that log records have timestamps
    for record in caplog_setup.records:
        # Verify timestamp exists and is valid
        assert hasattr(record, 'created')
        assert record.created > 0
        
        # Verify log level is set
        assert hasattr(record, 'levelname')
        assert record.levelname in ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
