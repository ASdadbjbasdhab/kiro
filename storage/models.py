"""
Data models for the Kiro Account Manager.

This module defines the data structures used throughout the application,
including Account and ConnectionInfo models.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict, Any


@dataclass
class Account:
    """
    Represents a Kiro account with encrypted credentials.
    
    This model matches the actual Kiro account JSON structure, storing
    specific fields for account identification, authentication tokens,
    plan information, and usage tracking.
    
    Attributes:
        id: Unique account identifier (None for new accounts)
        email: Account email address
        user_id: Kiro user ID
        access_token: Encrypted OAuth access token
        refresh_token: Encrypted OAuth refresh token
        plan_name: Subscription plan name (e.g., 'KIRO FREE')
        plan_tier: Plan tier identifier (e.g., 'Q_DEVELOPER_STANDALONE_FREE')
        credits_total: Total credits available in current period
        credits_used: Credits used in current period
        bonus_total: Total bonus credits available
        bonus_used: Bonus credits used
        metadata: Additional account metadata as JSON string (stores nested objects)
        created_at: Timestamp when account was created
        updated_at: Timestamp when account was last updated
    """
    email: str
    user_id: str
    access_token: str  # Encrypted
    refresh_token: str  # Encrypted
    plan_name: str
    plan_tier: str
    credits_total: float
    credits_used: float
    bonus_total: float
    bonus_used: float
    id: Optional[int] = None
    metadata: Optional[str] = None  # JSON string for nested objects (kiro_auth_token_raw, kiro_profile_raw, kiro_usage_raw)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


@dataclass
class ConnectionInfo:
    """
    Represents an active API key connection.
    
    Attributes:
        id: Unique connection identifier
        account_id: ID of the associated account
        api_key: Generated API key for this connection
        created_at: Timestamp when connection was created
    """
    account_id: int
    api_key: str
    id: Optional[int] = None
    created_at: Optional[datetime] = None


@dataclass
class ValidationResult:
    """
    Result of account validation.
    
    Attributes:
        is_valid: Whether the account data is valid
        errors: List of validation error messages
        missing_fields: List of field names that are missing
    """
    is_valid: bool
    errors: list[str]
    missing_fields: list[str]
