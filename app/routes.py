"""
Route handlers for the Kiro Account Manager web application.

This module defines all HTTP endpoints for the Flask application,
including account list display, file upload, and connection management.
"""

from flask import render_template, request, redirect, url_for, flash, jsonify, abort
from werkzeug.utils import secure_filename
from typing import List, Dict
from dataclasses import dataclass
import os


@dataclass
class AccountViewModel:
    """
    View model for displaying account information in templates.
    
    Attributes:
        id: Account database ID
        email: Account email address
        user_id: Kiro user ID
        plan_name: Subscription plan name
        credits_total: Total credits available
        credits_used: Credits used
        bonus_total: Total bonus credits
        bonus_used: Bonus credits used
        created_at: Account creation timestamp
        is_active: Whether account has an active connection
        api_key: API key if connection is active, None otherwise
    """
    id: int
    email: str
    user_id: str
    plan_name: str
    credits_total: float
    credits_used: float
    bonus_total: float
    bonus_used: float
    created_at: str
    is_active: bool
    api_key: str = None


def register_routes(app):
    """
    Register all route handlers with the Flask application.
    
    Args:
        app: Flask application instance with initialized services
    
    Requirements: 9.1, 9.2
    """
    
    @app.route('/')
    def index():
        """
        Render main page with account list and upload form.
        
        Retrieves all accounts from AccountService and all active connections
        from ConnectionService, then builds AccountViewModel list with account
        information and active status. Renders index.html template with accounts
        and active_connections context.
        
        Returns:
            Rendered HTML template with account list and upload form
        
        Requirements: 2.1, 2.3, 2.7, 9.2
        """
        # Retrieve all accounts from AccountService
        accounts = app.account_service.get_all_accounts()
        
        # Retrieve all active connections from ConnectionService
        active_connections = app.connection_service.get_active_connections()
        
        # Build AccountViewModel list with account info and active status
        account_view_models: List[AccountViewModel] = []
        for account in accounts:
            # Check if this account has an active connection
            is_active = account.id in active_connections
            api_key = active_connections[account.id].api_key if is_active else None
            
            # Format created_at timestamp
            created_at_str = account.created_at.strftime('%Y-%m-%d %H:%M:%S') if account.created_at else 'N/A'
            
            # Create view model
            view_model = AccountViewModel(
                id=account.id,
                email=account.email,
                user_id=account.user_id,
                plan_name=account.plan_name,
                credits_total=account.credits_total,
                credits_used=account.credits_used,
                bonus_total=account.bonus_total,
                bonus_used=account.bonus_used,
                created_at=created_at_str,
                is_active=is_active,
                api_key=api_key
            )
            account_view_models.append(view_model)
        
        # Render index.html template with accounts and active_connections context
        return render_template(
            'index.html',
            accounts=account_view_models,
            active_connections=active_connections
        )
    
    @app.route('/upload', methods=['POST'])
    def upload_account():
        """
        Handle account file upload with validation and error handling.
        
        Processes uploaded JSON files containing Kiro account data. Validates
        file extension, parses JSON content, validates account data, saves to
        database, and displays success or error messages.
        
        Form Parameters:
            file: Uploaded JSON file from multipart/form-data
        
        Returns:
            Redirect to index page with flash message
        
        Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 9.4
        """
        import json
        
        # Check if file is present in request (Requirements 1.1)
        if 'file' not in request.files:
            flash('No file selected. Please choose a JSON file to upload.', 'error')
            return redirect(url_for('index'))
        
        file = request.files['file']
        
        # Check if user selected a file
        if file.filename == '':
            flash('No file selected. Please choose a JSON file to upload.', 'error')
            return redirect(url_for('index'))
        
        # Sanitize filename to prevent path traversal attacks
        filename = secure_filename(file.filename)
        
        # Validate file extension is .json (Requirements 1.2, 1.3)
        if not filename.lower().endswith('.json'):
            app.logger.warning(f"File upload rejected: Invalid file type '{filename}' (not .json)")
            flash('Invalid file type. Only JSON files (.json) are allowed.', 'error')
            return redirect(url_for('index'))
        
        # Check file size (Requirements 1.2)
        # Flask's MAX_CONTENT_LENGTH handles this, but we can add explicit check
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)  # Reset file pointer
        
        max_size = 5 * 1024 * 1024  # 5MB
        if file_size > max_size:
            app.logger.warning(
                f"File upload rejected: File too large ({file_size / (1024 * 1024):.2f}MB, "
                f"max: 5MB) - filename: '{filename}'"
            )
            flash(f'File too large. Maximum size is 5MB. Your file is {file_size / (1024 * 1024):.2f}MB.', 'error')
            return redirect(url_for('index'))
        
        try:
            # Read file content (Requirements 1.4)
            file_content = file.read()
            
            # Parse file content with AccountService (Requirements 1.4)
            account_or_accounts = app.account_service.parse_account_file(file_content)
            
            # Handle both single account and array of accounts
            accounts_to_save = account_or_accounts if isinstance(account_or_accounts, list) else [account_or_accounts]
            
            # Validate and save each account
            saved_count = 0
            for account in accounts_to_save:
                # Convert Account object to dict for validation
                account_dict = {
                    'email': account.email,
                    'user_id': account.user_id,
                    'access_token': account.access_token,
                    'refresh_token': account.refresh_token,
                    'plan_name': account.plan_name
                }
                
                # Validate account data (Requirements 1.6)
                validation_result = app.account_service.validate_account(account_dict)
                
                if not validation_result.is_valid:
                    # Display error for missing fields (Requirements 1.6)
                    error_msg = '; '.join(validation_result.errors)
                    app.logger.warning(f"Account validation failed: {error_msg}")
                    flash(f'Validation failed: {error_msg}', 'error')
                    return redirect(url_for('index'))
                
                # Save account to database (Requirements 1.7)
                app.account_service.save_account(account)
                saved_count += 1
            
            # Display success message (Requirements 1.8)
            if saved_count == 1:
                app.logger.info(f"Successfully uploaded 1 account from file: '{filename}'")
                flash(f'Successfully uploaded 1 account.', 'success')
            else:
                app.logger.info(f"Successfully uploaded {saved_count} accounts from file: '{filename}'")
                flash(f'Successfully uploaded {saved_count} accounts.', 'success')
            
        except json.JSONDecodeError as e:
            # Display error for invalid JSON syntax (Requirements 1.5)
            app.logger.warning(
                f"JSON parsing failed for file '{filename}': {e.msg} at line {e.lineno}, "
                f"column {e.colno}"
            )
            flash(f'Invalid JSON syntax: {e.msg} at line {e.lineno}, column {e.colno}', 'error')
            return redirect(url_for('index'))
        
        except ValueError as e:
            # Display error for missing fields or other validation errors (Requirements 1.6)
            app.logger.warning(f"Validation error for file '{filename}': {str(e)}")
            flash(f'Validation error: {str(e)}', 'error')
            return redirect(url_for('index'))
        
        except Exception as e:
            # Display error for unexpected errors
            app.logger.error(f'Unexpected error during file upload: {e}', exc_info=True)
            flash(f'An error occurred while processing the file: {str(e)}', 'error')
            return redirect(url_for('index'))
        
        # Redirect to index page to display updated account list (Requirements 1.8)
        return redirect(url_for('index'))
    
    @app.route('/activate/<int:account_id>', methods=['POST'])
    def activate_account(account_id: int):
        """
        Activate account connection and generate API key.
        
        Calls ConnectionService.activate_connection() to generate a unique API key
        for the specified account. Displays the generated API key using Flask flash()
        for user visibility. Handles connection failures with appropriate error messages.
        
        Args:
            account_id: The ID of the account to activate
        
        Returns:
            Redirect to index page with flash message
        
        Requirements: 3.1, 4.1, 4.2, 5.1, 5.2, 5.5, 9.4
        """
        # Validate account_id is a positive integer
        if account_id <= 0:
            app.logger.warning(f"Activation failed: Invalid account ID: {account_id}")
            flash('Invalid account ID.', 'error')
            return redirect(url_for('index'))
        
        try:
            # Verify account exists
            account = app.account_service.get_account(account_id)
            if account is None:
                app.logger.warning(f"Activation failed: Account not found (ID: {account_id})")
                flash(f'Account not found (ID: {account_id}).', 'error')
                return redirect(url_for('index'))
            
            # Check if account is already active
            if app.connection_service.is_connection_active(account_id):
                app.logger.warning(
                    f"Activation failed: Account already active (ID: {account_id}, "
                    f"email: {account.email})"
                )
                flash(f'Account {account.email} is already active.', 'error')
                return redirect(url_for('index'))
            
            # Generate API key and activate connection (Requirements 3.1, 5.1)
            api_key = app.connection_service.activate_connection(account_id)
            
            # Display generated API key using flash (Requirements 4.1, 4.2)
            flash(f'Account {account.email} activated successfully! API Key: {api_key}', 'success')
            
        except Exception as e:
            # Handle connection failures with error messages (Requirements 5.5)
            app.logger.error(f'Failed to activate account {account_id}: {e}', exc_info=True)
            flash(f'Failed to activate account: {str(e)}', 'error')
        
        # Redirect to index page (Requirements 9.4)
        return redirect(url_for('index'))
    
    @app.route('/deactivate/<int:account_id>', methods=['POST'])
    def deactivate_account(account_id: int):
        """
        Deactivate account connection and remove API key.
        
        Calls ConnectionService.deactivate_connection() to remove the connection
        for the specified account. Displays success message using Flask flash()
        for user visibility. Handles deactivation failures with appropriate error messages.
        
        Args:
            account_id: The ID of the account to deactivate
        
        Returns:
            Redirect to index page with flash message
        
        Requirements: 5.7, 9.4
        """
        # Validate account_id is a positive integer
        if account_id <= 0:
            flash('Invalid account ID.', 'error')
            return redirect(url_for('index'))
        
        try:
            # Verify account exists
            account = app.account_service.get_account(account_id)
            if account is None:
                flash(f'Account not found (ID: {account_id}).', 'error')
                return redirect(url_for('index'))
            
            # Check if account has an active connection
            if not app.connection_service.is_connection_active(account_id):
                flash(f'Account {account.email} is not currently active.', 'error')
                return redirect(url_for('index'))
            
            # Deactivate connection (Requirements 5.7)
            success = app.connection_service.deactivate_connection(account_id)
            
            if success:
                # Display success message using flash (Requirements 9.4)
                flash(f'Account {account.email} deactivated successfully.', 'success')
            else:
                flash(f'Failed to deactivate account {account.email}.', 'error')
            
        except Exception as e:
            # Handle deactivation failures with error messages
            app.logger.error(f'Failed to deactivate account {account_id}: {e}', exc_info=True)
            flash(f'Failed to deactivate account: {str(e)}', 'error')
        
        # Redirect to index page (Requirements 9.4)
        return redirect(url_for('index'))
    
    @app.route('/delete/<int:account_id>', methods=['POST'])
    def delete_account(account_id: int):
        """
        Delete account from storage.
        
        Calls AccountService.delete_account() to remove the specified account
        from the database. Displays success message using Flask flash() for user
        visibility. Handles deletion failures with appropriate error messages.
        
        Args:
            account_id: The ID of the account to delete
        
        Returns:
            Redirect to index page with flash message
        
        Requirements: 10.7, 9.4
        """
        # Validate account_id is a positive integer
        if account_id <= 0:
            flash('Invalid account ID.', 'error')
            return redirect(url_for('index'))
        
        try:
            # Verify account exists
            account = app.account_service.get_account(account_id)
            if account is None:
                flash(f'Account not found (ID: {account_id}).', 'error')
                return redirect(url_for('index'))
            
            # Store email for success message before deletion
            account_email = account.email
            
            # Delete account from database (Requirements 10.7)
            success = app.account_service.delete_account(account_id)
            
            if success:
                # Display success message using flash (Requirements 9.4)
                flash(f'Account {account_email} deleted successfully.', 'success')
            else:
                flash(f'Failed to delete account {account_email}.', 'error')
            
        except Exception as e:
            # Handle deletion failures with error messages
            app.logger.error(f'Failed to delete account {account_id}: {e}', exc_info=True)
            flash(f'Failed to delete account: {str(e)}', 'error')
        
        # Redirect to index page (Requirements 9.4)
        return redirect(url_for('index'))
    
    @app.route('/health')
    def health():
        """
        Health check endpoint for deployment platform monitoring.
        
        Returns:
            JSON response with health status
        
        Requirements: 8.7
        """
        return jsonify({
            'status': 'healthy',
            'database': 'connected'
        })
