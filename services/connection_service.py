"""
Connection service for managing API keys and account connections.

This module provides the ConnectionService class for generating secure API keys
and managing active account connections.
"""

import secrets
import logging
from typing import Optional, Dict
from storage.database import Database
from storage.models import ConnectionInfo

# Get logger for this module
logger = logging.getLogger(__name__)


class ConnectionService:
    """
    Service for managing API key generation and account connections.
    
    This service handles the generation of cryptographically secure API keys
    and manages the lifecycle of active account connections.
    
    Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 5.1, 5.2, 5.3, 5.4, 5.7
    """
    
    def __init__(self, database: Database):
        """
        Initialize the connection service with a database reference.
        
        Args:
            database: Database instance for storing and retrieving connection data
        
        Example:
            >>> from storage.database import Database
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> service = ConnectionService(db)
        """
        self.database = database
    
    def generate_api_key(self) -> str:
        """
        Generate a cryptographically secure API key.
        
        Uses secrets.token_urlsafe(32) to generate a random, URL-safe API key
        that is at least 32 characters long and contains only alphanumeric
        characters plus '-' and '_'.
        
        Returns:
            A URL-safe base64-encoded string of at least 32 characters.
            The actual length will be 43 characters due to base64 encoding
            of 32 random bytes.
        
        Requirements: 3.1, 3.2, 3.3
        
        Example:
            >>> from storage.database import Database
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> service = ConnectionService(db)
            >>> api_key = service.generate_api_key()
            >>> len(api_key) >= 32
            True
            >>> import re
            >>> bool(re.match(r'^[A-Za-z0-9_-]+$', api_key))
            True
        
        Note:
            secrets.token_urlsafe(32) generates 32 random bytes and encodes them
            as a URL-safe base64 string, resulting in approximately 43 characters.
            This provides 256 bits of entropy, which is cryptographically secure.
        """
        return secrets.token_urlsafe(32)
    
    def activate_connection(self, account_id: int) -> str:
        """
        Activate a connection for an account by generating and storing an API key.
        
        Generates a unique API key and stores it in the database associated with
        the given account ID. If the account already has an active connection,
        this will raise an error from the database due to the unique constraint.
        
        Args:
            account_id: The ID of the account to activate
        
        Returns:
            The generated API key for this connection
        
        Raises:
            sqlite3.IntegrityError: If the account already has an active connection
                                   or if the generated API key is not unique
        
        Requirements: 3.4, 3.5, 3.6, 5.1, 5.2, 6.6
        
        Example:
            >>> from storage.database import Database
            >>> from storage.models import Account
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> account = Account(username='user@example.com',
            ...                   encrypted_credentials='encrypted',
            ...                   account_type='standard')
            >>> account_id = db.insert_account(account)
            >>> service = ConnectionService(db)
            >>> api_key = service.activate_connection(account_id)
            >>> len(api_key) >= 32
            True
        """
        # Log connection activation attempt (Requirements 6.6)
        logger.info(f"Attempting to activate connection for account ID: {account_id}")
        
        # Generate API key and verify uniqueness
        max_attempts = 10
        for attempt in range(max_attempts):
            api_key = self.generate_api_key()
            
            # Check if this key already exists
            existing = self.database.get_connection_by_api_key(api_key)
            if existing is None:
                # Key is unique, store it
                self.database.insert_connection(account_id, api_key)
                
                # Log successful connection activation (Requirements 6.6)
                logger.info(
                    f"Connection activated successfully for account ID: {account_id} "
                    f"(API key generated, length: {len(api_key)} characters)"
                )
                
                return api_key
            else:
                # Log collision (rare but possible)
                logger.warning(
                    f"API key collision detected on attempt {attempt + 1}/{max_attempts} "
                    f"for account ID: {account_id}"
                )
        
        # If we couldn't generate a unique key after max_attempts, raise an error
        error_msg = f"Failed to generate unique API key after {max_attempts} attempts"
        logger.error(f"{error_msg} for account ID: {account_id}")
        raise RuntimeError(error_msg)
    
    def deactivate_connection(self, account_id: int) -> bool:
        """
        Deactivate a connection by removing it from the database.
        
        Args:
            account_id: The ID of the account whose connection to deactivate
        
        Returns:
            True if connection was removed, False if no connection existed
        
        Requirements: 5.7, 6.6
        
        Example:
            >>> from storage.database import Database
            >>> from storage.models import Account
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> account = Account(username='user@example.com',
            ...                   encrypted_credentials='encrypted',
            ...                   account_type='standard')
            >>> account_id = db.insert_account(account)
            >>> service = ConnectionService(db)
            >>> api_key = service.activate_connection(account_id)
            >>> service.deactivate_connection(account_id)
            True
            >>> service.deactivate_connection(account_id)
            False
        """
        # Log connection deactivation attempt (Requirements 6.6)
        logger.info(f"Attempting to deactivate connection for account ID: {account_id}")
        
        result = self.database.delete_connection(account_id)
        
        # Log deactivation result (Requirements 6.6)
        if result:
            logger.info(f"Connection deactivated successfully for account ID: {account_id}")
        else:
            logger.warning(
                f"No active connection found to deactivate for account ID: {account_id}"
            )
        
        return result
    
    def get_active_connections(self) -> Dict[int, ConnectionInfo]:
        """
        Get all active connections as a dictionary mapping account ID to ConnectionInfo.
        
        Returns:
            Dictionary mapping account_id to ConnectionInfo objects
        
        Requirements: 5.3, 5.4
        
        Example:
            >>> from storage.database import Database
            >>> from storage.models import Account
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> account = Account(username='user@example.com',
            ...                   encrypted_credentials='encrypted',
            ...                   account_type='standard')
            >>> account_id = db.insert_account(account)
            >>> service = ConnectionService(db)
            >>> api_key = service.activate_connection(account_id)
            >>> connections = service.get_active_connections()
            >>> account_id in connections
            True
            >>> connections[account_id].api_key == api_key
            True
        """
        connections = self.database.get_all_connections()
        return {conn.account_id: conn for conn in connections}
    
    def validate_api_key(self, api_key: str) -> Optional[int]:
        """
        Validate an API key and return the associated account ID.
        
        Args:
            api_key: The API key to validate
        
        Returns:
            The account ID associated with the API key, or None if invalid
        
        Requirements: 5.2, 5.3
        
        Example:
            >>> from storage.database import Database
            >>> from storage.models import Account
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> account = Account(username='user@example.com',
            ...                   encrypted_credentials='encrypted',
            ...                   account_type='standard')
            >>> account_id = db.insert_account(account)
            >>> service = ConnectionService(db)
            >>> api_key = service.activate_connection(account_id)
            >>> service.validate_api_key(api_key) == account_id
            True
            >>> service.validate_api_key('invalid_key') is None
            True
        """
        connection = self.database.get_connection_by_api_key(api_key)
        return connection.account_id if connection else None
    
    def is_connection_active(self, account_id: int) -> bool:
        """
        Check if an account has an active connection.
        
        Args:
            account_id: The ID of the account to check
        
        Returns:
            True if the account has an active connection, False otherwise
        
        Requirements: 5.4
        
        Example:
            >>> from storage.database import Database
            >>> from storage.models import Account
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> account = Account(username='user@example.com',
            ...                   encrypted_credentials='encrypted',
            ...                   account_type='standard')
            >>> account_id = db.insert_account(account)
            >>> service = ConnectionService(db)
            >>> service.is_connection_active(account_id)
            False
            >>> api_key = service.activate_connection(account_id)
            >>> service.is_connection_active(account_id)
            True
            >>> service.deactivate_connection(account_id)
            True
            >>> service.is_connection_active(account_id)
            False
        """
        connections = self.get_active_connections()
        return account_id in connections
