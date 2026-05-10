"""
Database layer for managing SQLite database connection and schema.

This module provides the Database class for managing account data and active
connections using SQLite with proper schema initialization and indexing.
"""

import sqlite3
from typing import Optional, List
from datetime import datetime
from storage.models import Account, ConnectionInfo


class Database:
    """
    Database connection manager for SQLite with schema initialization.
    
    Manages the SQLite database connection and provides schema initialization
    for accounts and active_connections tables with appropriate indexes.
    """
    
    def __init__(self, db_path: str):
        """
        Initialize database connection.
        
        Args:
            db_path: Path to the SQLite database file. If the file doesn't exist,
                    it will be created when initialize_schema() is called.
        
        Example:
            >>> db = Database('accounts.db')
            >>> db.initialize_schema()
        """
        self.db_path = db_path
        self._connection: Optional[sqlite3.Connection] = None
    
    @property
    def connection(self) -> sqlite3.Connection:
        """
        Get or create database connection.
        
        Returns:
            Active SQLite connection with row factory configured
        """
        if self._connection is None:
            self._connection = sqlite3.connect(self.db_path, check_same_thread=False)
            self._connection.row_factory = sqlite3.Row
            # Enable foreign key constraints
            self._connection.execute("PRAGMA foreign_keys = ON")
        return self._connection
    
    def initialize_schema(self):
        """
        Create database tables and indexes if they don't exist.
        
        Creates two tables:
        - accounts: Stores account data with encrypted credentials
        - active_connections: Tracks active API key connections
        
        Also creates indexes on api_key and account_id columns for fast lookups.
        
        Requirements: 10.1, 10.2
        
        Example:
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> # Tables and indexes are now created
        """
        cursor = self.connection.cursor()
        
        # Create accounts table with Kiro-specific fields
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL,
                user_id TEXT NOT NULL,
                access_token TEXT NOT NULL,
                refresh_token TEXT NOT NULL,
                plan_name TEXT NOT NULL,
                plan_tier TEXT NOT NULL,
                credits_total REAL NOT NULL,
                credits_used REAL NOT NULL,
                bonus_total REAL NOT NULL,
                bonus_used REAL NOT NULL,
                metadata TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create active_connections table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS active_connections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                account_id INTEGER NOT NULL,
                api_key TEXT NOT NULL UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE CASCADE
            )
        """)
        
        # Create index on api_key for fast lookups
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_api_key 
            ON active_connections(api_key)
        """)
        
        # Create index on account_id for fast lookups
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_account_id 
            ON active_connections(account_id)
        """)
        
        self.connection.commit()
    
    def close(self):
        """
        Close the database connection.
        
        Example:
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> db.close()
        """
        if self._connection is not None:
            self._connection.close()
            self._connection = None
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - closes connection."""
        self.close()
    
    def insert_account(self, account: Account) -> int:
        """
        Insert a new account into the database.
        
        Args:
            account: Account object to insert (id field is ignored)
        
        Returns:
            The ID of the newly inserted account
        
        Requirements: 2.2, 2.6, 10.2, 10.7
        
        Example:
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> account = Account(
            ...     email='user@example.com',
            ...     user_id='user_123',
            ...     access_token='encrypted_access_token',
            ...     refresh_token='encrypted_refresh_token',
            ...     plan_name='KIRO FREE',
            ...     plan_tier='Q_DEVELOPER_STANDALONE_FREE',
            ...     credits_total=50.0,
            ...     credits_used=0.0,
            ...     bonus_total=500.0,
            ...     bonus_used=0.0
            ... )
            >>> account_id = db.insert_account(account)
            >>> account_id > 0
            True
        """
        cursor = self.connection.cursor()
        cursor.execute(
            """
            INSERT INTO accounts (
                email, user_id, access_token, refresh_token, 
                plan_name, plan_tier, credits_total, credits_used, 
                bonus_total, bonus_used, metadata
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                account.email, account.user_id, account.access_token, account.refresh_token,
                account.plan_name, account.plan_tier, account.credits_total, account.credits_used,
                account.bonus_total, account.bonus_used, account.metadata
            )
        )
        self.connection.commit()
        return cursor.lastrowid
    
    def get_all_accounts(self) -> List[Account]:
        """
        Retrieve all accounts from the database.
        
        Returns:
            List of Account objects
        
        Requirements: 2.2, 2.6, 10.2, 10.7
        
        Example:
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> accounts = db.get_all_accounts()
            >>> isinstance(accounts, list)
            True
        """
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT id, email, user_id, access_token, refresh_token, 
                   plan_name, plan_tier, credits_total, credits_used, 
                   bonus_total, bonus_used, metadata, created_at, updated_at
            FROM accounts
            ORDER BY created_at DESC
            """
        )
        rows = cursor.fetchall()
        
        accounts = []
        for row in rows:
            account = Account(
                id=row['id'],
                email=row['email'],
                user_id=row['user_id'],
                access_token=row['access_token'],
                refresh_token=row['refresh_token'],
                plan_name=row['plan_name'],
                plan_tier=row['plan_tier'],
                credits_total=row['credits_total'],
                credits_used=row['credits_used'],
                bonus_total=row['bonus_total'],
                bonus_used=row['bonus_used'],
                metadata=row['metadata'],
                created_at=datetime.fromisoformat(row['created_at']) if row['created_at'] else None,
                updated_at=datetime.fromisoformat(row['updated_at']) if row['updated_at'] else None
            )
            accounts.append(account)
        
        return accounts
    
    def get_account(self, account_id: int) -> Optional[Account]:
        """
        Retrieve a specific account by ID.
        
        Args:
            account_id: The ID of the account to retrieve
        
        Returns:
            Account object if found, None otherwise
        
        Requirements: 2.2, 2.6, 10.2, 10.7
        
        Example:
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> account = Account(
            ...     email='user@example.com',
            ...     user_id='user_123',
            ...     access_token='encrypted_access_token',
            ...     refresh_token='encrypted_refresh_token',
            ...     plan_name='KIRO FREE',
            ...     plan_tier='Q_DEVELOPER_STANDALONE_FREE',
            ...     credits_total=50.0,
            ...     credits_used=0.0,
            ...     bonus_total=500.0,
            ...     bonus_used=0.0
            ... )
            >>> account_id = db.insert_account(account)
            >>> retrieved = db.get_account(account_id)
            >>> retrieved.email
            'user@example.com'
        """
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT id, email, user_id, access_token, refresh_token,
                   plan_name, plan_tier, credits_total, credits_used,
                   bonus_total, bonus_used, metadata, created_at, updated_at
            FROM accounts
            WHERE id = ?
            """,
            (account_id,)
        )
        row = cursor.fetchone()
        
        if row is None:
            return None
        
        return Account(
            id=row['id'],
            email=row['email'],
            user_id=row['user_id'],
            access_token=row['access_token'],
            refresh_token=row['refresh_token'],
            plan_name=row['plan_name'],
            plan_tier=row['plan_tier'],
            credits_total=row['credits_total'],
            credits_used=row['credits_used'],
            bonus_total=row['bonus_total'],
            bonus_used=row['bonus_used'],
            metadata=row['metadata'],
            created_at=datetime.fromisoformat(row['created_at']) if row['created_at'] else None,
            updated_at=datetime.fromisoformat(row['updated_at']) if row['updated_at'] else None
        )
    
    def delete_account(self, account_id: int) -> bool:
        """
        Delete an account from the database.
        
        Args:
            account_id: The ID of the account to delete
        
        Returns:
            True if account was deleted, False if account didn't exist
        
        Requirements: 2.2, 2.6, 10.2, 10.7
        
        Example:
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> account = Account(
            ...     email='user@example.com',
            ...     user_id='user_123',
            ...     access_token='encrypted_access_token',
            ...     refresh_token='encrypted_refresh_token',
            ...     plan_name='KIRO FREE',
            ...     plan_tier='Q_DEVELOPER_STANDALONE_FREE',
            ...     credits_total=50.0,
            ...     credits_used=0.0,
            ...     bonus_total=500.0,
            ...     bonus_used=0.0
            ... )
            >>> account_id = db.insert_account(account)
            >>> db.delete_account(account_id)
            True
            >>> db.get_account(account_id) is None
            True
        """
        cursor = self.connection.cursor()
        cursor.execute(
            """
            DELETE FROM accounts
            WHERE id = ?
            """,
            (account_id,)
        )
        self.connection.commit()
        return cursor.rowcount > 0
    
    def insert_connection(self, account_id: int, api_key: str) -> int:
        """
        Insert a new active connection into the database.
        
        Args:
            account_id: The ID of the account to connect
            api_key: The generated API key for this connection
        
        Returns:
            The ID of the newly inserted connection
        
        Requirements: 5.3, 5.4, 10.4
        
        Example:
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> account = Account(
            ...     email='user@example.com',
            ...     user_id='user_123',
            ...     access_token='encrypted_access_token',
            ...     refresh_token='encrypted_refresh_token',
            ...     plan_name='KIRO FREE',
            ...     plan_tier='Q_DEVELOPER_STANDALONE_FREE',
            ...     credits_total=50.0,
            ...     credits_used=0.0,
            ...     bonus_total=500.0,
            ...     bonus_used=0.0
            ... )
            >>> account_id = db.insert_account(account)
            >>> connection_id = db.insert_connection(account_id, 'test_api_key_12345')
            >>> connection_id > 0
            True
        """
        cursor = self.connection.cursor()
        cursor.execute(
            """
            INSERT INTO active_connections (account_id, api_key)
            VALUES (?, ?)
            """,
            (account_id, api_key)
        )
        self.connection.commit()
        return cursor.lastrowid
    
    def delete_connection(self, account_id: int) -> bool:
        """
        Delete an active connection from the database.
        
        Args:
            account_id: The ID of the account whose connection to remove
        
        Returns:
            True if connection was deleted, False if connection didn't exist
        
        Requirements: 5.3, 5.4, 10.4
        
        Example:
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> account = Account(
            ...     email='user@example.com',
            ...     user_id='user_123',
            ...     access_token='encrypted_access_token',
            ...     refresh_token='encrypted_refresh_token',
            ...     plan_name='KIRO FREE',
            ...     plan_tier='Q_DEVELOPER_STANDALONE_FREE',
            ...     credits_total=50.0,
            ...     credits_used=0.0,
            ...     bonus_total=500.0,
            ...     bonus_used=0.0
            ... )
            >>> account_id = db.insert_account(account)
            >>> db.insert_connection(account_id, 'test_api_key_12345')
            1
            >>> db.delete_connection(account_id)
            True
        """
        cursor = self.connection.cursor()
        cursor.execute(
            """
            DELETE FROM active_connections
            WHERE account_id = ?
            """,
            (account_id,)
        )
        self.connection.commit()
        return cursor.rowcount > 0
    
    def get_connection_by_api_key(self, api_key: str) -> Optional[ConnectionInfo]:
        """
        Retrieve a connection by its API key.
        
        Args:
            api_key: The API key to look up
        
        Returns:
            ConnectionInfo object if found, None otherwise
        
        Requirements: 5.3, 5.4, 10.4
        
        Example:
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> account = Account(
            ...     email='user@example.com',
            ...     user_id='user_123',
            ...     access_token='encrypted_access_token',
            ...     refresh_token='encrypted_refresh_token',
            ...     plan_name='KIRO FREE',
            ...     plan_tier='Q_DEVELOPER_STANDALONE_FREE',
            ...     credits_total=50.0,
            ...     credits_used=0.0,
            ...     bonus_total=500.0,
            ...     bonus_used=0.0
            ... )
            >>> account_id = db.insert_account(account)
            >>> db.insert_connection(account_id, 'test_api_key_12345')
            1
            >>> conn = db.get_connection_by_api_key('test_api_key_12345')
            >>> conn.api_key
            'test_api_key_12345'
        """
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT id, account_id, api_key, created_at
            FROM active_connections
            WHERE api_key = ?
            """,
            (api_key,)
        )
        row = cursor.fetchone()
        
        if row is None:
            return None
        
        return ConnectionInfo(
            id=row['id'],
            account_id=row['account_id'],
            api_key=row['api_key'],
            created_at=datetime.fromisoformat(row['created_at']) if row['created_at'] else None
        )
    
    def get_all_connections(self) -> List[ConnectionInfo]:
        """
        Retrieve all active connections from the database.
        
        Returns:
            List of ConnectionInfo objects
        
        Requirements: 5.3, 5.4, 10.4
        
        Example:
            >>> db = Database(':memory:')
            >>> db.initialize_schema()
            >>> account = Account(
            ...     email='user@example.com',
            ...     user_id='user_123',
            ...     access_token='encrypted_access_token',
            ...     refresh_token='encrypted_refresh_token',
            ...     plan_name='KIRO FREE',
            ...     plan_tier='Q_DEVELOPER_STANDALONE_FREE',
            ...     credits_total=50.0,
            ...     credits_used=0.0,
            ...     bonus_total=500.0,
            ...     bonus_used=0.0
            ... )
            >>> account_id = db.insert_account(account)
            >>> db.insert_connection(account_id, 'test_api_key_12345')
            1
            >>> connections = db.get_all_connections()
            >>> len(connections)
            1
        """
        cursor = self.connection.cursor()
        cursor.execute(
            """
            SELECT id, account_id, api_key, created_at
            FROM active_connections
            ORDER BY created_at DESC
            """
        )
        rows = cursor.fetchall()
        
        connections = []
        for row in rows:
            connection = ConnectionInfo(
                id=row['id'],
                account_id=row['account_id'],
                api_key=row['api_key'],
                created_at=datetime.fromisoformat(row['created_at']) if row['created_at'] else None
            )
            connections.append(connection)
        
        return connections
