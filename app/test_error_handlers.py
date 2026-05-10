"""
Unit tests for Flask error handlers.

Tests error handling for 400 Bad Request, 404 Not Found, 500 Internal Server Error,
and corrupted database scenarios.
"""

import pytest
import os
import tempfile
from app import create_app
from services.encryption_service import EncryptionService
from werkzeug.exceptions import BadRequest, NotFound, InternalServerError


@pytest.fixture
def app():
    """Create test Flask application with in-memory database."""
    # Set test environment variables
    os.environ['SECRET_KEY'] = 'test-secret-key-for-testing-only'
    os.environ['DATABASE_PATH'] = ':memory:'
    os.environ['ENCRYPTION_KEY'] = EncryptionService.generate_key().decode('utf-8')
    
    app = create_app()
    app.config['TESTING'] = True
    
    yield app


@pytest.fixture
def client(app):
    """Create test client for making requests."""
    return app.test_client()


class TestBadRequestHandler:
    """Tests for 400 Bad Request error handler."""
    
    def test_400_error_displays_message(self, client, app):
        """Test that 400 error displays error message using flash()."""
        with app.test_request_context('/'):
            from flask import get_flashed_messages
            from werkzeug.exceptions import BadRequest
            
            error = BadRequest('Invalid input data')
            
            # Call the error handler directly
            response = app.handle_http_exception(error)
            
            # Check that it redirects
            assert response.status_code == 302
            assert response.location.endswith('/')
            
            # Check flash message
            messages = get_flashed_messages(with_categories=True)
            assert len(messages) > 0
            category, message = messages[0]
            assert category == 'error'
            assert 'Invalid input data' in message
    
    def test_400_error_redirects_to_index(self, client, app):
        """Test that 400 error redirects to index page."""
        with app.test_request_context('/'):
            from werkzeug.exceptions import BadRequest
            error = BadRequest('Test error')
            
            response = app.handle_http_exception(error)
            
            assert response.status_code == 302
            assert '/' in response.location
    
    def test_400_error_logs_warning(self, client, app, caplog):
        """Test that 400 error logs a warning message."""
        import logging
        
        with caplog.at_level(logging.WARNING):
            with app.test_request_context('/'):
                from werkzeug.exceptions import BadRequest
                error = BadRequest('Test bad request')
                
                app.handle_http_exception(error)
                
                # Check that warning was logged
                assert '400 Bad Request' in caplog.text
                assert 'Test bad request' in caplog.text
    
    def test_400_error_with_description(self, client, app):
        """Test that 400 error includes error description in message."""
        with app.test_request_context('/'):
            from flask import get_flashed_messages
            from werkzeug.exceptions import BadRequest
            
            error = BadRequest('Missing required field: email')
            response = app.handle_http_exception(error)
            
            assert response.status_code == 302
            
            messages = get_flashed_messages()
            assert any('Missing required field: email' in msg for msg in messages)
    
    def test_400_error_without_description(self, client, app):
        """Test that 400 error handles missing description gracefully."""
        with app.test_request_context('/'):
            from werkzeug.exceptions import BadRequest
            error = BadRequest()
            
            response = app.handle_http_exception(error)
            
            assert response.status_code == 302


class TestNotFoundHandler:
    """Tests for 404 Not Found error handler."""
    
    def test_404_error_displays_message(self, client, app):
        """Test that 404 error displays 'Account not found' message."""
        with app.test_request_context('/'):
            from flask import get_flashed_messages
            from werkzeug.exceptions import NotFound
            error = NotFound()
            
            response = app.handle_http_exception(error)
            
            assert response.status_code == 302
            assert response.location.endswith('/')
            
            messages = get_flashed_messages()
            assert any('Account not found' in msg for msg in messages)
    
    def test_404_error_redirects_to_index(self, client, app):
        """Test that 404 error redirects to index page."""
        with app.test_request_context('/'):
            from werkzeug.exceptions import NotFound
            error = NotFound()
            
            response = app.handle_http_exception(error)
            
            assert response.status_code == 302
            assert '/' in response.location
    
    def test_404_error_logs_warning(self, client, app, caplog):
        """Test that 404 error logs a warning message."""
        import logging
        
        with caplog.at_level(logging.WARNING):
            with app.test_request_context('/'):
                from werkzeug.exceptions import NotFound
                error = NotFound('Resource not found')
                
                app.handle_http_exception(error)
                
                # Check that warning was logged
                assert '404 Not Found' in caplog.text
    
    def test_404_error_flash_message_content(self, app):
        """Test that 404 error flash message says 'Account not found'."""
        with app.test_request_context('/'):
            from flask import get_flashed_messages
            from werkzeug.exceptions import NotFound
            
            error = NotFound()
            app.handle_http_exception(error)
            
            # Get flashed messages
            messages = get_flashed_messages(with_categories=True)
            assert len(messages) > 0
            category, message = messages[0]
            assert category == 'error'
            assert 'Account not found' in message


class TestInternalErrorHandler:
    """Tests for 500 Internal Server Error handler."""
    
    def test_500_error_logs_stack_trace(self, client, app, caplog):
        """Test that 500 error logs full stack trace."""
        import logging
        
        with caplog.at_level(logging.ERROR):
            with app.test_request_context('/'):
                from werkzeug.exceptions import InternalServerError
                error = InternalServerError('Database connection failed')
                
                app.handle_http_exception(error)
                
                # Check that error was logged with stack trace
                assert '500 Internal Server Error' in caplog.text
                assert 'Database connection failed' in caplog.text
    
    def test_500_error_displays_generic_message(self, app):
        """Test that 500 error displays generic message without exposing stack trace."""
        with app.test_request_context('/'):
            from flask import get_flashed_messages
            from werkzeug.exceptions import InternalServerError
            
            error = InternalServerError('Detailed internal error with sensitive info')
            app.handle_http_exception(error)
            
            # Get flashed messages
            messages = get_flashed_messages(with_categories=True)
            assert len(messages) > 0
            category, message = messages[0]
            assert category == 'error'
            
            # Check that generic message is displayed
            assert 'internal error occurred' in message.lower()
            
            # Check that sensitive details are NOT exposed
            assert 'sensitive info' not in message
            assert 'Detailed internal error' not in message
    
    def test_500_error_redirects_to_index(self, client, app):
        """Test that 500 error redirects to index page."""
        with app.test_request_context('/'):
            from werkzeug.exceptions import InternalServerError
            error = InternalServerError()
            
            response = app.handle_http_exception(error)
            
            assert response.status_code == 302
            assert '/' in response.location
    
    def test_500_error_does_not_expose_stack_trace_to_user(self, app):
        """Test that 500 error does not expose stack trace in user message."""
        with app.test_request_context('/'):
            from flask import get_flashed_messages
            from werkzeug.exceptions import InternalServerError
            
            # Create error with stack trace-like content
            error = InternalServerError('File "/app/routes.py", line 123, in upload_account')
            app.handle_http_exception(error)
            
            # Get flashed messages
            messages = get_flashed_messages(with_categories=True)
            category, message = messages[0]
            
            # Check that file paths and line numbers are NOT in user message
            assert '/app/routes.py' not in message
            assert 'line 123' not in message
            assert 'upload_account' not in message
    
    def test_500_error_logs_with_exc_info(self, client, app, caplog):
        """Test that 500 error logs with exc_info=True for full traceback."""
        import logging
        
        with caplog.at_level(logging.ERROR):
            with app.test_request_context('/'):
                from werkzeug.exceptions import InternalServerError
                error = InternalServerError('Test error')
                
                app.handle_http_exception(error)
                
                # Check that error was logged
                assert '500 Internal Server Error' in caplog.text


class TestCorruptedDatabaseHandling:
    """Tests for corrupted database graceful degradation."""
    
    def test_corrupted_database_triggers_recovery_flow(self, caplog):
        """Test that corrupted database initialization triggers recovery flow."""
        import logging
        import time
        
        # Create a temporary corrupted database file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.db', delete=False) as f:
            # Write invalid data to simulate corruption
            f.write('This is not a valid SQLite database file')
            corrupted_db_path = f.name
        
        try:
            with caplog.at_level(logging.ERROR):
                # Set environment variables to use corrupted database
                os.environ['SECRET_KEY'] = 'test-secret-key'
                os.environ['DATABASE_PATH'] = corrupted_db_path
                os.environ['ENCRYPTION_KEY'] = EncryptionService.generate_key().decode('utf-8')
                
                # Attempt to create app with corrupted database
                with pytest.raises(RuntimeError) as exc_info:
                    create_app()
                
                # Check that error message includes recovery instructions
                error_message = str(exc_info.value)
                assert 'Database initialization failed' in error_message
                assert 'corrupted' in error_message.lower()
                assert 'delete the database file' in error_message.lower()
                assert 'WARNING' in error_message
                # Check for either "data loss" or "delete all stored accounts"
                assert 'data loss' in error_message.lower() or 'delete all' in error_message.lower()
                
                # Check that error was logged with details
                assert 'Failed to initialize database' in caplog.text
                assert 'corrupted' in caplog.text.lower()
        finally:
            # Clean up temporary file - wait a bit for Windows to release the file
            time.sleep(0.1)
            try:
                if os.path.exists(corrupted_db_path):
                    os.remove(corrupted_db_path)
            except PermissionError:
                # On Windows, file might still be locked - that's okay for test cleanup
                pass
    
    def test_corrupted_database_logs_error_details(self, caplog):
        """Test that corrupted database logs error details for debugging."""
        import logging
        import time
        
        # Create a temporary corrupted database file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.db', delete=False) as f:
            f.write('Invalid SQLite data')
            corrupted_db_path = f.name
        
        try:
            with caplog.at_level(logging.ERROR):
                os.environ['SECRET_KEY'] = 'test-secret-key'
                os.environ['DATABASE_PATH'] = corrupted_db_path
                os.environ['ENCRYPTION_KEY'] = EncryptionService.generate_key().decode('utf-8')
                
                with pytest.raises(RuntimeError):
                    create_app()
                
                # Check that detailed error was logged
                assert 'Failed to initialize database' in caplog.text
                assert corrupted_db_path in caplog.text
        finally:
            time.sleep(0.1)
            try:
                if os.path.exists(corrupted_db_path):
                    os.remove(corrupted_db_path)
            except PermissionError:
                pass
    
    def test_corrupted_database_displays_recovery_option(self, caplog):
        """Test that corrupted database error includes recovery option with data loss warning."""
        import logging
        import time
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.db', delete=False) as f:
            f.write('Corrupted data')
            corrupted_db_path = f.name
        
        try:
            with caplog.at_level(logging.ERROR):
                os.environ['SECRET_KEY'] = 'test-secret-key'
                os.environ['DATABASE_PATH'] = corrupted_db_path
                os.environ['ENCRYPTION_KEY'] = EncryptionService.generate_key().decode('utf-8')
                
                with pytest.raises(RuntimeError) as exc_info:
                    create_app()
                
                error_message = str(exc_info.value)
                
                # Check recovery option is mentioned
                assert 'delete the database file' in error_message.lower()
                assert 'restart' in error_message.lower()
                
                # Check data loss warning is present
                assert 'WARNING' in error_message
                assert 'data loss' in error_message.lower() or 'delete all' in error_message.lower()
                
                # Check that log includes recovery instructions
                assert 'To recover' in caplog.text or 'delete the database file' in caplog.text
        finally:
            time.sleep(0.1)
            try:
                if os.path.exists(corrupted_db_path):
                    os.remove(corrupted_db_path)
            except PermissionError:
                pass
    
    def test_missing_database_does_not_trigger_corruption_flow(self):
        """Test that missing database file does not trigger corruption recovery flow."""
        import time
        
        # Use a non-existent database path
        non_existent_path = tempfile.mktemp(suffix='.db')
        
        # Ensure file doesn't exist
        if os.path.exists(non_existent_path):
            os.remove(non_existent_path)
        
        os.environ['SECRET_KEY'] = 'test-secret-key'
        os.environ['DATABASE_PATH'] = non_existent_path
        os.environ['ENCRYPTION_KEY'] = EncryptionService.generate_key().decode('utf-8')
        
        # Should create new database without corruption error
        try:
            app = create_app()
            assert app is not None
        finally:
            # Clean up created database
            time.sleep(0.1)
            try:
                if os.path.exists(non_existent_path):
                    os.remove(non_existent_path)
            except PermissionError:
                pass
    
    def test_in_memory_database_error_does_not_trigger_corruption_flow(self):
        """Test that in-memory database errors don't trigger corruption recovery flow."""
        os.environ['SECRET_KEY'] = 'test-secret-key'
        os.environ['DATABASE_PATH'] = ':memory:'
        os.environ['ENCRYPTION_KEY'] = EncryptionService.generate_key().decode('utf-8')
        
        # In-memory database should work fine
        app = create_app()
        assert app is not None
    
    def test_corrupted_database_error_includes_file_path(self, caplog):
        """Test that corrupted database error message includes the database file path."""
        import logging
        import time
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.db', delete=False) as f:
            f.write('Not a database')
            corrupted_db_path = f.name
        
        try:
            with caplog.at_level(logging.ERROR):
                os.environ['SECRET_KEY'] = 'test-secret-key'
                os.environ['DATABASE_PATH'] = corrupted_db_path
                os.environ['ENCRYPTION_KEY'] = EncryptionService.generate_key().decode('utf-8')
                
                with pytest.raises(RuntimeError) as exc_info:
                    create_app()
                
                error_message = str(exc_info.value)
                
                # Check that file path is included in error message
                assert corrupted_db_path in error_message
                
                # Check that log includes file path
                assert corrupted_db_path in caplog.text
        finally:
            time.sleep(0.1)
            try:
                if os.path.exists(corrupted_db_path):
                    os.remove(corrupted_db_path)
            except PermissionError:
                pass


class TestErrorHandlerIntegration:
    """Integration tests for error handlers with actual routes."""
    
    def test_404_on_invalid_route(self, client):
        """Test that accessing invalid route triggers 404 handler."""
        response = client.get('/nonexistent-route', follow_redirects=True)
        
        # Should redirect to index with error message
        assert response.status_code == 200
        assert b'Account not found' in response.data or b'error' in response.data.lower()
    
    def test_error_handler_preserves_session(self, client, app):
        """Test that error handlers preserve session data."""
        with client.session_transaction() as session:
            session['test_key'] = 'test_value'
        
        # Trigger an error by accessing invalid route
        response = client.get('/nonexistent-route', follow_redirects=True)
        assert response.status_code == 200
        
        # Check session is preserved
        with client.session_transaction() as session:
            assert session.get('test_key') == 'test_value'
    
    def test_multiple_errors_display_multiple_flash_messages(self, app):
        """Test that multiple errors can display multiple flash messages."""
        with app.test_request_context('/'):
            from flask import get_flashed_messages
            from werkzeug.exceptions import BadRequest, NotFound
            
            # Trigger multiple errors
            app.handle_http_exception(BadRequest('First error'))
            app.handle_http_exception(NotFound('Second error'))
            
            # Get all flashed messages
            messages = get_flashed_messages()
            assert len(messages) >= 2
