"""
Account service for managing Kiro accounts with JSON parsing.

This module provides the AccountService class for parsing JSON account files,
validating account data, and managing account lifecycle with encrypted credentials.
"""

import json
from typing import Union, List, Optional
from storage.models import Account, ValidationResult
from storage.database import Database
from services.encryption_service import EncryptionService


class AccountService:
    """
    Service for managing Kiro accounts with JSON parsing and encryption.
    
    Handles parsing JSON files containing Kiro account data, extracting required
    fields, encrypting sensitive tokens, and storing nested objects in metadata.
    """
    
    def __init__(self, database: Database, encryption_service: EncryptionService):
        """
        Initialize the account service.
        
        Args:
            database: Database instance for account persistence
            encryption_service: EncryptionService instance for credential encryption
        
        Example:
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> encryption = EncryptionService(EncryptionService.generate_key())
            >>> service = AccountService(db, encryption)
        """
        self.database = database
        self.encryption_service = encryption_service
    
    def parse_account_file(self, file_content: bytes) -> Union[Account, List[Account]]:
        """
        Parse JSON file and return Account object(s).
        
        Handles both single account object and array of accounts. Extracts required
        fields, encrypts access_token and refresh_token, and stores nested objects
        (kiro_auth_token_raw, kiro_profile_raw, kiro_usage_raw) in metadata field.
        
        Args:
            file_content: Raw bytes from uploaded JSON file
        
        Returns:
            Single Account object if JSON contains one account,
            List of Account objects if JSON contains an array
        
        Raises:
            json.JSONDecodeError: If JSON syntax is invalid
            ValueError: If required fields are missing or invalid
        
        Requirements: 1.4, 7.1, 7.2, 7.3, 7.4, 7.5, 7.6, 7.7
        
        Example:
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> encryption = EncryptionService(EncryptionService.generate_key())
            >>> service = AccountService(db, encryption)
            >>> json_data = b'{"email": "user@example.com", "user_id": "123", ...}'
            >>> account = service.parse_account_file(json_data)
            >>> account.email
            'user@example.com'
        """
        # Parse JSON with descriptive error handling
        try:
            data = json.loads(file_content.decode('utf-8'))
        except json.JSONDecodeError as e:
            raise json.JSONDecodeError(
                f"Invalid JSON syntax: {e.msg} at line {e.lineno}, column {e.colno}",
                e.doc,
                e.pos
            )
        except UnicodeDecodeError as e:
            raise ValueError(f"Invalid file encoding: {e}. Expected UTF-8.")
        
        # Handle both single object and array of objects
        if isinstance(data, list):
            # Array of accounts (Requirements 7.7)
            if len(data) == 0:
                raise ValueError("JSON array is empty. Expected at least one account.")
            return [self._parse_single_account(account_data) for account_data in data]
        elif isinstance(data, dict):
            # Single account object (Requirements 7.6)
            return self._parse_single_account(data)
        else:
            raise ValueError(
                f"Invalid JSON structure. Expected object or array, got {type(data).__name__}."
            )
    
    def _parse_single_account(self, account_data: dict) -> Account:
        """
        Parse a single account dictionary into an Account object.
        
        Args:
            account_data: Dictionary containing account fields from JSON
        
        Returns:
            Account object with encrypted credentials
        
        Raises:
            ValueError: If required fields are missing
        
        Requirements: 7.1, 7.2, 7.3, 7.4
        """
        # Define required fields
        required_fields = [
            'email',
            'user_id',
            'access_token',
            'refresh_token',
            'plan_name'
        ]
        
        # Check for missing required fields (Requirements 1.6, 7.2)
        missing_fields = [field for field in required_fields if field not in account_data]
        if missing_fields:
            raise ValueError(
                f"Missing required fields: {', '.join(missing_fields)}. "
                f"Required fields are: {', '.join(required_fields)}"
            )
        
        # Extract required fields
        email = account_data['email']
        user_id = account_data['user_id']
        access_token = account_data['access_token']
        refresh_token = account_data['refresh_token']
        plan_name = account_data['plan_name']
        
        # Extract optional fields with defaults
        plan_tier = account_data.get('plan_tier', '')
        credits_total = float(account_data.get('credits_total', 0.0))
        credits_used = float(account_data.get('credits_used', 0.0))
        bonus_total = float(account_data.get('bonus_total', 0.0))
        bonus_used = float(account_data.get('bonus_used', 0.0))
        
        # Encrypt sensitive tokens before storage (Requirements 10.5)
        encrypted_access_token = self.encryption_service.encrypt(access_token)
        encrypted_refresh_token = self.encryption_service.encrypt(refresh_token)
        
        # Store nested objects in metadata field as JSON string
        metadata = {}
        if 'kiro_auth_token_raw' in account_data:
            metadata['kiro_auth_token_raw'] = account_data['kiro_auth_token_raw']
        if 'kiro_profile_raw' in account_data:
            metadata['kiro_profile_raw'] = account_data['kiro_profile_raw']
        if 'kiro_usage_raw' in account_data:
            metadata['kiro_usage_raw'] = account_data['kiro_usage_raw']
        
        # Add any other fields to metadata
        metadata_fields = [
            'id', 'login_provider', 'token_type', 'expires_at', 'login_hint',
            'usage_reset_at', 'bonus_expire_days', 'status', 'quota_query_last_error',
            'quota_query_last_error_at', 'usage_updated_at', 'created_at', 'last_used'
        ]
        for field in metadata_fields:
            if field in account_data:
                metadata[field] = account_data[field]
        
        metadata_json = json.dumps(metadata) if metadata else None
        
        # Create Account object
        return Account(
            email=email,
            user_id=user_id,
            access_token=encrypted_access_token,
            refresh_token=encrypted_refresh_token,
            plan_name=plan_name,
            plan_tier=plan_tier,
            credits_total=credits_total,
            credits_used=credits_used,
            bonus_total=bonus_total,
            bonus_used=bonus_used,
            metadata=metadata_json
        )
    
    def validate_account(self, account_data: dict) -> ValidationResult:
        """
        Validate that account data contains all required fields.
        
        Checks that the account dictionary contains all required fields for
        creating a valid Kiro account. Returns a ValidationResult with
        validation status, error messages, and list of missing fields.
        
        Args:
            account_data: Dictionary containing account fields from JSON
        
        Returns:
            ValidationResult with is_valid, errors list, and missing_fields list
        
        Requirements: 1.6, 7.2
        
        Example:
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> encryption = EncryptionService(EncryptionService.generate_key())
            >>> service = AccountService(db, encryption)
            >>> data = {'email': 'user@example.com', 'user_id': '123'}
            >>> result = service.validate_account(data)
            >>> result.is_valid
            False
            >>> 'access_token' in result.missing_fields
            True
        """
        # Define required fields
        required_fields = [
            'email',
            'user_id',
            'access_token',
            'refresh_token',
            'plan_name'
        ]
        
        # Check for missing required fields
        missing_fields = [field for field in required_fields if field not in account_data]
        
        # Build error messages
        errors = []
        if missing_fields:
            errors.append(
                f"Missing required fields: {', '.join(missing_fields)}"
            )
        
        # Determine if valid
        is_valid = len(missing_fields) == 0
        
        return ValidationResult(
            is_valid=is_valid,
            errors=errors,
            missing_fields=missing_fields
        )
    
    def save_account(self, account: Account) -> int:
        """
        Encrypt credentials and save account to database.
        
        Takes an Account object, ensures credentials are encrypted, and
        persists it to the database. Returns the database-assigned account ID.
        
        Args:
            account: Account object to save (credentials should already be encrypted)
        
        Returns:
            The ID of the saved account
        
        Requirements: 1.7, 2.2, 2.6, 10.2, 10.7
        
        Example:
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> encryption = EncryptionService(EncryptionService.generate_key())
            >>> service = AccountService(db, encryption)
            >>> account = Account(
            ...     email='user@example.com',
            ...     user_id='user_123',
            ...     access_token=encryption.encrypt('access_token'),
            ...     refresh_token=encryption.encrypt('refresh_token'),
            ...     plan_name='KIRO FREE',
            ...     plan_tier='Q_DEVELOPER_STANDALONE_FREE',
            ...     credits_total=50.0,
            ...     credits_used=0.0,
            ...     bonus_total=500.0,
            ...     bonus_used=0.0
            ... )
            >>> account_id = service.save_account(account)
            >>> account_id > 0
            True
        """
        return self.database.insert_account(account)
    
    def get_all_accounts(self) -> List[Account]:
        """
        Retrieve and decrypt all accounts from database.
        
        Fetches all accounts from the database. Note that credentials remain
        encrypted in the Account objects - they should be decrypted only when
        needed for connection.
        
        Returns:
            List of Account objects with encrypted credentials
        
        Requirements: 1.7, 2.2, 2.6, 10.2, 10.7
        
        Example:
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> encryption = EncryptionService(EncryptionService.generate_key())
            >>> service = AccountService(db, encryption)
            >>> accounts = service.get_all_accounts()
            >>> isinstance(accounts, list)
            True
        """
        return self.database.get_all_accounts()
    
    def get_account(self, account_id: int) -> Optional[Account]:
        """
        Retrieve single account by ID.
        
        Fetches a specific account from the database by its ID. Returns None
        if the account doesn't exist.
        
        Args:
            account_id: The ID of the account to retrieve
        
        Returns:
            Account object if found, None otherwise
        
        Requirements: 1.7, 2.2, 2.6, 10.2, 10.7
        
        Example:
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> encryption = EncryptionService(EncryptionService.generate_key())
            >>> service = AccountService(db, encryption)
            >>> account = service.get_account(999)
            >>> account is None
            True
        """
        return self.database.get_account(account_id)
    
    def delete_account(self, account_id: int) -> bool:
        """
        Remove account from database.
        
        Deletes the specified account from the database. Returns True if the
        account was deleted, False if it didn't exist.
        
        Args:
            account_id: The ID of the account to delete
        
        Returns:
            True if account was deleted, False if account didn't exist
        
        Requirements: 1.7, 2.2, 2.6, 10.2, 10.7
        
        Example:
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> encryption = EncryptionService(EncryptionService.generate_key())
            >>> service = AccountService(db, encryption)
            >>> result = service.delete_account(999)
            >>> result
            False
        """
        return self.database.delete_account(account_id)
