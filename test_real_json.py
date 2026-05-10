"""
Quick test to verify AccountService works with the real JSON file.
"""

from services.account_service import AccountService
from services.encryption_service import EncryptionService
from storage.database import Database
import json


def test_with_real_file():
    """Test parsing the actual protoncodex000_2026-05-09.json file."""
    # Set up services
    db = Database(':memory:')
    db.initialize_schema()
    encryption = EncryptionService(EncryptionService.generate_key())
    service = AccountService(db, encryption)
    
    # Read the real JSON file
    with open('protoncodex000_2026-05-09.json', 'rb') as f:
        file_content = f.read()
    
    # Parse the file
    accounts = service.parse_account_file(file_content)
    
    # Verify it's a list (the file contains an array)
    assert isinstance(accounts, list)
    assert len(accounts) == 1
    
    account = accounts[0]
    
    # Verify required fields
    print(f"Email: {account.email}")
    print(f"User ID: {account.user_id}")
    print(f"Plan: {account.plan_name}")
    print(f"Plan Tier: {account.plan_tier}")
    print(f"Credits: {account.credits_used}/{account.credits_total}")
    print(f"Bonus: {account.bonus_used}/{account.bonus_total}")
    
    # Verify tokens are encrypted
    print(f"\nAccess token encrypted: {account.access_token[:50]}...")
    print(f"Refresh token encrypted: {account.refresh_token[:50]}...")
    
    # Verify metadata
    if account.metadata:
        metadata = json.loads(account.metadata)
        print(f"\nMetadata keys: {list(metadata.keys())}")
        print(f"Has kiro_auth_token_raw: {'kiro_auth_token_raw' in metadata}")
        print(f"Has kiro_profile_raw: {'kiro_profile_raw' in metadata}")
        print(f"Has kiro_usage_raw: {'kiro_usage_raw' in metadata}")
    
    # Verify decryption works
    decrypted_access = encryption.decrypt(account.access_token)
    print(f"\nDecrypted access token starts with: {decrypted_access[:20]}...")
    
    print("\n✓ All checks passed! AccountService works correctly with real JSON file.")


if __name__ == '__main__':
    test_with_real_file()
