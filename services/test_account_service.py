"""
Unit tests for AccountService.

Tests JSON parsing, validation, encryption, and account management functionality.
"""

import json
import pytest
from services.account_service import AccountService
from services.encryption_service import EncryptionService
from storage.database import Database
from storage.models import Account


@pytest.fixture
def database():
    """Create an in-memory database for testing."""
    db = Database(':memory:')
    db.initialize_schema()
    return db


@pytest.fixture
def encryption_service():
    """Create an encryption service for testing."""
    key = EncryptionService.generate_key()
    return EncryptionService(key)


@pytest.fixture
def account_service(database, encryption_service):
    """Create an account service for testing."""
    return AccountService(database, encryption_service)


@pytest.fixture
def valid_single_account_json():
    """Valid JSON for a single account."""
    return json.dumps({
        "email": "test@example.com",
        "user_id": "user_123",
        "access_token": "access_token_value",
        "refresh_token": "refresh_token_value",
        "plan_name": "KIRO FREE",
        "plan_tier": "Q_DEVELOPER_STANDALONE_FREE",
        "credits_total": 50.0,
        "credits_used": 10.0,
        "bonus_total": 500.0,
        "bonus_used": 50.0,
        "kiro_auth_token_raw": {
            "accessToken": "access_token_value",
            "userId": "user_123"
        },
        "kiro_profile_raw": {
            "name": "Test User"
        },
        "kiro_usage_raw": {
            "totalUsage": 10.0
        }
    }).encode('utf-8')


@pytest.fixture
def valid_array_accounts_json():
    """Valid JSON for an array of accounts."""
    return json.dumps([
        {
            "email": "user1@example.com",
            "user_id": "user_1",
            "access_token": "access_1",
            "refresh_token": "refresh_1",
            "plan_name": "KIRO FREE"
        },
        {
            "email": "user2@example.com",
            "user_id": "user_2",
            "access_token": "access_2",
            "refresh_token": "refresh_2",
            "plan_name": "KIRO PRO"
        }
    ]).encode('utf-8')


class TestParseAccountFile:
    """Tests for parse_account_file method."""
    
    def test_parse_valid_single_account(self, account_service, valid_single_account_json):
        """Test parsing a valid single account JSON."""
        # Requirements: 1.4, 7.1, 7.6
        account = account_service.parse_account_file(valid_single_account_json)
        
        assert isinstance(account, Account)
        assert account.email == "test@example.com"
        assert account.user_id == "user_123"
        assert account.plan_name == "KIRO FREE"
        assert account.plan_tier == "Q_DEVELOPER_STANDALONE_FREE"
        assert account.credits_total == 50.0
        assert account.credits_used == 10.0
        assert account.bonus_total == 500.0
        assert account.bonus_used == 50.0
        
        # Verify tokens are encrypted (not plaintext)
        assert account.access_token != "access_token_value"
        assert account.refresh_token != "refresh_token_value"
        
        # Verify metadata contains nested objects
        assert account.metadata is not None
        metadata = json.loads(account.metadata)
        assert 'kiro_auth_token_raw' in metadata
        assert 'kiro_profile_raw' in metadata
        assert 'kiro_usage_raw' in metadata
    
    def test_parse_valid_array_of_accounts(self, account_service, valid_array_accounts_json):
        """Test parsing a valid array of accounts JSON."""
        # Requirements: 7.7
        accounts = account_service.parse_account_file(valid_array_accounts_json)
        
        assert isinstance(accounts, list)
        assert len(accounts) == 2
        
        assert accounts[0].email == "user1@example.com"
        assert accounts[0].user_id == "user_1"
        assert accounts[0].plan_name == "KIRO FREE"
        
        assert accounts[1].email == "user2@example.com"
        assert accounts[1].user_id == "user_2"
        assert accounts[1].plan_name == "KIRO PRO"
    
    def test_parse_invalid_json_syntax(self, account_service):
        """Test parsing invalid JSON syntax raises descriptive error."""
        # Requirements: 1.5, 7.5
        invalid_json = b'{"email": "test@example.com", invalid json}'
        
        with pytest.raises(json.JSONDecodeError) as exc_info:
            account_service.parse_account_file(invalid_json)
        
        assert "Invalid JSON syntax" in str(exc_info.value)
    
    def test_parse_missing_required_field_email(self, account_service):
        """Test parsing JSON missing email field raises error."""
        # Requirements: 1.6, 7.2
        missing_email = json.dumps({
            "user_id": "user_123",
            "access_token": "access_token",
            "refresh_token": "refresh_token",
            "plan_name": "KIRO FREE"
        }).encode('utf-8')
        
        with pytest.raises(ValueError) as exc_info:
            account_service.parse_account_file(missing_email)
        
        assert "Missing required fields: email" in str(exc_info.value)
    
    def test_parse_missing_required_field_user_id(self, account_service):
        """Test parsing JSON missing user_id field raises error."""
        # Requirements: 1.6, 7.2
        missing_user_id = json.dumps({
            "email": "test@example.com",
            "access_token": "access_token",
            "refresh_token": "refresh_token",
            "plan_name": "KIRO FREE"
        }).encode('utf-8')
        
        with pytest.raises(ValueError) as exc_info:
            account_service.parse_account_file(missing_user_id)
        
        assert "Missing required fields: user_id" in str(exc_info.value)
    
    def test_parse_missing_required_field_access_token(self, account_service):
        """Test parsing JSON missing access_token field raises error."""
        # Requirements: 1.6, 7.2
        missing_access_token = json.dumps({
            "email": "test@example.com",
            "user_id": "user_123",
            "refresh_token": "refresh_token",
            "plan_name": "KIRO FREE"
        }).encode('utf-8')
        
        with pytest.raises(ValueError) as exc_info:
            account_service.parse_account_file(missing_access_token)
        
        assert "Missing required fields: access_token" in str(exc_info.value)
    
    def test_parse_missing_multiple_required_fields(self, account_service):
        """Test parsing JSON missing multiple required fields."""
        # Requirements: 1.6, 7.2
        missing_multiple = json.dumps({
            "email": "test@example.com"
        }).encode('utf-8')
        
        with pytest.raises(ValueError) as exc_info:
            account_service.parse_account_file(missing_multiple)
        
        error_msg = str(exc_info.value)
        assert "Missing required fields" in error_msg
        assert "user_id" in error_msg
        assert "access_token" in error_msg
        assert "refresh_token" in error_msg
        assert "plan_name" in error_msg
    
    def test_parse_empty_array(self, account_service):
        """Test parsing empty JSON array raises error."""
        # Requirements: 7.7
        empty_array = b'[]'
        
        with pytest.raises(ValueError) as exc_info:
            account_service.parse_account_file(empty_array)
        
        assert "JSON array is empty" in str(exc_info.value)
    
    def test_parse_invalid_json_type(self, account_service):
        """Test parsing JSON with invalid root type raises error."""
        # Requirements: 7.5
        invalid_type = b'"just a string"'
        
        with pytest.raises(ValueError) as exc_info:
            account_service.parse_account_file(invalid_type)
        
        assert "Invalid JSON structure" in str(exc_info.value)
    
    def test_parse_invalid_encoding(self, account_service):
        """Test parsing file with invalid encoding raises error."""
        # Requirements: 1.5, 7.5
        # Invalid UTF-8 bytes
        invalid_encoding = b'\xff\xfe{"email": "test"}'
        
        with pytest.raises(ValueError) as exc_info:
            account_service.parse_account_file(invalid_encoding)
        
        assert "Invalid file encoding" in str(exc_info.value)
    
    def test_parse_with_optional_fields_missing(self, account_service):
        """Test parsing JSON with only required fields (optional fields missing)."""
        # Requirements: 7.1, 7.3
        minimal_json = json.dumps({
            "email": "test@example.com",
            "user_id": "user_123",
            "access_token": "access_token",
            "refresh_token": "refresh_token",
            "plan_name": "KIRO FREE"
        }).encode('utf-8')
        
        account = account_service.parse_account_file(minimal_json)
        
        assert account.email == "test@example.com"
        assert account.plan_tier == ""  # Default value
        assert account.credits_total == 0.0  # Default value
        assert account.credits_used == 0.0  # Default value
        assert account.bonus_total == 0.0  # Default value
        assert account.bonus_used == 0.0  # Default value
    
    def test_tokens_are_encrypted(self, account_service, encryption_service):
        """Test that access_token and refresh_token are encrypted before storage."""
        # Requirements: 10.5
        json_data = json.dumps({
            "email": "test@example.com",
            "user_id": "user_123",
            "access_token": "plaintext_access_token",
            "refresh_token": "plaintext_refresh_token",
            "plan_name": "KIRO FREE"
        }).encode('utf-8')
        
        account = account_service.parse_account_file(json_data)
        
        # Verify tokens are encrypted (not plaintext)
        assert account.access_token != "plaintext_access_token"
        assert account.refresh_token != "plaintext_refresh_token"
        
        # Verify tokens can be decrypted back to original values
        decrypted_access = encryption_service.decrypt(account.access_token)
        decrypted_refresh = encryption_service.decrypt(account.refresh_token)
        
        assert decrypted_access == "plaintext_access_token"
        assert decrypted_refresh == "plaintext_refresh_token"
    
    def test_nested_objects_stored_in_metadata(self, account_service, valid_single_account_json):
        """Test that nested objects are stored in metadata field as JSON string."""
        # Requirements: 7.4
        account = account_service.parse_account_file(valid_single_account_json)
        
        assert account.metadata is not None
        metadata = json.loads(account.metadata)
        
        # Verify nested objects are preserved
        assert 'kiro_auth_token_raw' in metadata
        assert metadata['kiro_auth_token_raw']['accessToken'] == "access_token_value"
        assert metadata['kiro_auth_token_raw']['userId'] == "user_123"
        
        assert 'kiro_profile_raw' in metadata
        assert metadata['kiro_profile_raw']['name'] == "Test User"
        
        assert 'kiro_usage_raw' in metadata
        assert metadata['kiro_usage_raw']['totalUsage'] == 10.0
    
    def test_parse_real_kiro_account_structure(self, account_service):
        """Test parsing actual Kiro account JSON structure from protoncodex000_2026-05-09.json."""
        # Requirements: 7.1, 7.3, 7.4, 7.6
        real_json = json.dumps({
            "id": "kiro_2c4e7917c21d48cfa45e701a6fcab387",
            "email": "protoncodex000@protonmail.com",
            "user_id": "d-9067c98495.f41894a8-1001-7051-f276-a6682595950b",
            "login_provider": "Github",
            "access_token": "aoaAAAAAGn-9Xggt_rxXk_1uE5zrZ_t-9TP8g3O1_OnOs_6bVFP1wbBefewmjACHwHKt3MVgjqBDYiTuPER6vdExkBkc0",
            "refresh_token": "aorAAAAAGpsVyoq3FO-TvHsbINRbPptUqEkPe3YYVcj8fmQbgUqGnbALDCoI5jT2ECZBjrpaxIFiGQj3AfNb6IJvwBkc0",
            "token_type": "Bearer",
            "expires_at": 1778316664,
            "login_hint": "protoncodex000@protonmail.com",
            "plan_name": "KIRO FREE",
            "plan_tier": "Q_DEVELOPER_STANDALONE_FREE",
            "credits_total": 50.0,
            "credits_used": 0.0,
            "bonus_total": 500.0,
            "bonus_used": 0.0,
            "usage_reset_at": 1780272000,
            "bonus_expire_days": 24,
            "kiro_auth_token_raw": {
                "accessToken": "aoaAAAAAGn-9Xggt_rxXk_1uE5zrZ_t-9TP8g3O1_OnOs_6bVFP1wbBefewmjACHwHKt3MVgjqBDYiTuPER6vdExkBkc0",
                "authMethod": "social",
                "email": "protoncodex000@protonmail.com"
            },
            "kiro_profile_raw": {
                "arn": "arn:aws:codewhisperer:us-east-1:699475941385:profile/EHGA3GRVQMUK",
                "name": "Github"
            },
            "kiro_usage_raw": {
                "daysUntilReset": 0,
                "nextDateReset": 1780272000.0
            }
        }).encode('utf-8')
        
        account = account_service.parse_account_file(real_json)
        
        # Verify required fields
        assert account.email == "protoncodex000@protonmail.com"
        assert account.user_id == "d-9067c98495.f41894a8-1001-7051-f276-a6682595950b"
        assert account.plan_name == "KIRO FREE"
        assert account.plan_tier == "Q_DEVELOPER_STANDALONE_FREE"
        assert account.credits_total == 50.0
        assert account.credits_used == 0.0
        assert account.bonus_total == 500.0
        assert account.bonus_used == 0.0
        
        # Verify tokens are encrypted
        assert account.access_token != "aoaAAAAAGn-9Xggt_rxXk_1uE5zrZ_t-9TP8g3O1_OnOs_6bVFP1wbBefewmjACHwHKt3MVgjqBDYiTuPER6vdExkBkc0"
        
        # Verify metadata contains nested objects and additional fields
        metadata = json.loads(account.metadata)
        assert 'kiro_auth_token_raw' in metadata
        assert 'kiro_profile_raw' in metadata
        assert 'kiro_usage_raw' in metadata
        assert 'id' in metadata
        assert 'login_provider' in metadata
        assert 'token_type' in metadata
        assert 'expires_at' in metadata
        assert metadata['expires_at'] == 1778316664


class TestValidateAccount:
    """Tests for validate_account method."""
    
    def test_validate_account_with_all_required_fields(self, account_service):
        """Test validation passes when all required fields are present."""
        # Requirements: 1.6, 7.2
        account_data = {
            "email": "test@example.com",
            "user_id": "user_123",
            "access_token": "access_token_value",
            "refresh_token": "refresh_token_value",
            "plan_name": "KIRO FREE"
        }
        
        result = account_service.validate_account(account_data)
        
        assert result.is_valid is True
        assert len(result.errors) == 0
        assert len(result.missing_fields) == 0
    
    def test_validate_account_missing_email(self, account_service):
        """Test validation fails when email is missing."""
        # Requirements: 1.6, 7.2
        account_data = {
            "user_id": "user_123",
            "access_token": "access_token_value",
            "refresh_token": "refresh_token_value",
            "plan_name": "KIRO FREE"
        }
        
        result = account_service.validate_account(account_data)
        
        assert result.is_valid is False
        assert len(result.errors) == 1
        assert "Missing required fields: email" in result.errors[0]
        assert "email" in result.missing_fields
        assert len(result.missing_fields) == 1
    
    def test_validate_account_missing_user_id(self, account_service):
        """Test validation fails when user_id is missing."""
        # Requirements: 1.6, 7.2
        account_data = {
            "email": "test@example.com",
            "access_token": "access_token_value",
            "refresh_token": "refresh_token_value",
            "plan_name": "KIRO FREE"
        }
        
        result = account_service.validate_account(account_data)
        
        assert result.is_valid is False
        assert "user_id" in result.missing_fields
    
    def test_validate_account_missing_access_token(self, account_service):
        """Test validation fails when access_token is missing."""
        # Requirements: 1.6, 7.2
        account_data = {
            "email": "test@example.com",
            "user_id": "user_123",
            "refresh_token": "refresh_token_value",
            "plan_name": "KIRO FREE"
        }
        
        result = account_service.validate_account(account_data)
        
        assert result.is_valid is False
        assert "access_token" in result.missing_fields
    
    def test_validate_account_missing_refresh_token(self, account_service):
        """Test validation fails when refresh_token is missing."""
        # Requirements: 1.6, 7.2
        account_data = {
            "email": "test@example.com",
            "user_id": "user_123",
            "access_token": "access_token_value",
            "plan_name": "KIRO FREE"
        }
        
        result = account_service.validate_account(account_data)
        
        assert result.is_valid is False
        assert "refresh_token" in result.missing_fields
    
    def test_validate_account_missing_plan_name(self, account_service):
        """Test validation fails when plan_name is missing."""
        # Requirements: 1.6, 7.2
        account_data = {
            "email": "test@example.com",
            "user_id": "user_123",
            "access_token": "access_token_value",
            "refresh_token": "refresh_token_value"
        }
        
        result = account_service.validate_account(account_data)
        
        assert result.is_valid is False
        assert "plan_name" in result.missing_fields
    
    def test_validate_account_missing_multiple_fields(self, account_service):
        """Test validation fails when multiple required fields are missing."""
        # Requirements: 1.6, 7.2
        account_data = {
            "email": "test@example.com"
        }
        
        result = account_service.validate_account(account_data)
        
        assert result.is_valid is False
        assert len(result.errors) == 1
        assert "Missing required fields" in result.errors[0]
        assert "user_id" in result.missing_fields
        assert "access_token" in result.missing_fields
        assert "refresh_token" in result.missing_fields
        assert "plan_name" in result.missing_fields
        assert len(result.missing_fields) == 4
    
    def test_validate_account_with_extra_fields(self, account_service):
        """Test validation passes when extra optional fields are present."""
        # Requirements: 1.6, 7.2
        account_data = {
            "email": "test@example.com",
            "user_id": "user_123",
            "access_token": "access_token_value",
            "refresh_token": "refresh_token_value",
            "plan_name": "KIRO FREE",
            "plan_tier": "Q_DEVELOPER_STANDALONE_FREE",
            "credits_total": 50.0,
            "credits_used": 10.0,
            "bonus_total": 500.0,
            "bonus_used": 50.0,
            "extra_field": "extra_value"
        }
        
        result = account_service.validate_account(account_data)
        
        assert result.is_valid is True
        assert len(result.errors) == 0
        assert len(result.missing_fields) == 0
    
    def test_validate_empty_account_data(self, account_service):
        """Test validation fails when account data is empty."""
        # Requirements: 1.6, 7.2
        account_data = {}
        
        result = account_service.validate_account(account_data)
        
        assert result.is_valid is False
        assert len(result.missing_fields) == 5  # All 5 required fields missing
        assert "email" in result.missing_fields
        assert "user_id" in result.missing_fields
        assert "access_token" in result.missing_fields
        assert "refresh_token" in result.missing_fields
        assert "plan_name" in result.missing_fields


# Property-Based Tests

from hypothesis import given, strategies as st


@st.composite
def account_dict_strategy(draw):
    """
    Generate valid account dictionaries for property testing.
    
    Generates account data with all required fields using hypothesis strategies.
    """
    return {
        'email': draw(st.emails()),
        'user_id': draw(st.text(min_size=1, max_size=100, alphabet=st.characters(blacklist_categories=('Cs',)))),
        'access_token': draw(st.text(min_size=10, max_size=200, alphabet=st.characters(blacklist_categories=('Cs',)))),
        'refresh_token': draw(st.text(min_size=10, max_size=200, alphabet=st.characters(blacklist_categories=('Cs',)))),
        'plan_name': draw(st.sampled_from(['KIRO FREE', 'KIRO PRO', 'KIRO ENTERPRISE'])),
        'plan_tier': draw(st.text(min_size=0, max_size=50, alphabet=st.characters(blacklist_categories=('Cs',)))),
        'credits_total': draw(st.floats(min_value=0.0, max_value=10000.0, allow_nan=False, allow_infinity=False)),
        'credits_used': draw(st.floats(min_value=0.0, max_value=10000.0, allow_nan=False, allow_infinity=False)),
        'bonus_total': draw(st.floats(min_value=0.0, max_value=10000.0, allow_nan=False, allow_infinity=False)),
        'bonus_used': draw(st.floats(min_value=0.0, max_value=10000.0, allow_nan=False, allow_infinity=False))
    }


class TestPropertyBasedTests:
    """Property-based tests for AccountService."""
    
    @given(account_dict_strategy())
    def test_json_round_trip(self, account_data):
        """
        **Property 4: JSON Round-Trip**
        
        **Validates: Requirements 7.1, 7.3**
        
        For any valid account dictionary, serializing to JSON then parsing
        should return an Account with equivalent data. This verifies that
        email, user_id, and plan_name are preserved correctly through the
        JSON serialization/deserialization cycle.
        
        Feature: kiro-account-manager-gui
        """
        # Create services for testing
        db = Database(':memory:')
        db.initialize_schema()
        encryption = EncryptionService(EncryptionService.generate_key())
        service = AccountService(db, encryption)
        
        # Serialize to JSON
        json_str = json.dumps(account_data)
        json_bytes = json_str.encode('utf-8')
        
        # Parse back to Account object
        parsed_account = service.parse_account_file(json_bytes)
        
        # Verify required fields are preserved correctly
        assert parsed_account.email == account_data['email']
        assert parsed_account.user_id == account_data['user_id']
        assert parsed_account.plan_name == account_data['plan_name']
        
        # Verify optional fields are preserved (with defaults if not present)
        assert parsed_account.plan_tier == account_data.get('plan_tier', '')
        assert parsed_account.credits_total == account_data.get('credits_total', 0.0)
        assert parsed_account.credits_used == account_data.get('credits_used', 0.0)
        assert parsed_account.bonus_total == account_data.get('bonus_total', 0.0)
        assert parsed_account.bonus_used == account_data.get('bonus_used', 0.0)
        
        # Verify tokens are encrypted (not plaintext)
        assert parsed_account.access_token != account_data['access_token']
        assert parsed_account.refresh_token != account_data['refresh_token']
        
        # Verify tokens can be decrypted back to original values
        decrypted_access = encryption.decrypt(parsed_account.access_token)
        decrypted_refresh = encryption.decrypt(parsed_account.refresh_token)
        assert decrypted_access == account_data['access_token']
        assert decrypted_refresh == account_data['refresh_token']



class TestAccountManagementMethods:
    """Tests for account management methods (save, get, delete)."""
    
    def test_save_account_encrypts_credentials(self, account_service, encryption_service):
        """Test that save_account encrypts credentials before storage."""
        # Requirements: 10.5
        # Create account with plaintext tokens
        plaintext_access = "plaintext_access_token"
        plaintext_refresh = "plaintext_refresh_token"
        
        # Encrypt tokens
        encrypted_access = encryption_service.encrypt(plaintext_access)
        encrypted_refresh = encryption_service.encrypt(plaintext_refresh)
        
        account = Account(
            email="test@example.com",
            user_id="user_123",
            access_token=encrypted_access,
            refresh_token=encrypted_refresh,
            plan_name="KIRO FREE",
            plan_tier="Q_DEVELOPER_STANDALONE_FREE",
            credits_total=50.0,
            credits_used=0.0,
            bonus_total=500.0,
            bonus_used=0.0
        )
        
        # Save account
        account_id = account_service.save_account(account)
        
        # Retrieve account from database
        retrieved = account_service.get_account(account_id)
        
        # Verify credentials are encrypted (not plaintext)
        assert retrieved.access_token != plaintext_access
        assert retrieved.refresh_token != plaintext_refresh
        
        # Verify credentials are the encrypted versions
        assert retrieved.access_token == encrypted_access
        assert retrieved.refresh_token == encrypted_refresh
        
        # Verify credentials can be decrypted
        decrypted_access = encryption_service.decrypt(retrieved.access_token)
        decrypted_refresh = encryption_service.decrypt(retrieved.refresh_token)
        assert decrypted_access == plaintext_access
        assert decrypted_refresh == plaintext_refresh
    
    def test_get_all_accounts_decrypts_correctly(self, account_service, encryption_service):
        """Test that get_all_accounts retrieves accounts with encrypted credentials."""
        # Requirements: 10.5
        # Create and save multiple accounts
        accounts_data = [
            {
                "email": "user1@example.com",
                "user_id": "user_1",
                "access_token": "access_1",
                "refresh_token": "refresh_1",
                "plan_name": "KIRO FREE"
            },
            {
                "email": "user2@example.com",
                "user_id": "user_2",
                "access_token": "access_2",
                "refresh_token": "refresh_2",
                "plan_name": "KIRO PRO"
            }
        ]
        
        saved_ids = []
        for data in accounts_data:
            account = Account(
                email=data["email"],
                user_id=data["user_id"],
                access_token=encryption_service.encrypt(data["access_token"]),
                refresh_token=encryption_service.encrypt(data["refresh_token"]),
                plan_name=data["plan_name"],
                plan_tier="",
                credits_total=0.0,
                credits_used=0.0,
                bonus_total=0.0,
                bonus_used=0.0
            )
            account_id = account_service.save_account(account)
            saved_ids.append(account_id)
        
        # Retrieve all accounts
        all_accounts = account_service.get_all_accounts()
        
        # Verify we got all accounts
        assert len(all_accounts) == 2
        
        # Verify accounts have correct data
        assert all_accounts[0].email in ["user1@example.com", "user2@example.com"]
        assert all_accounts[1].email in ["user1@example.com", "user2@example.com"]
        
        # Verify credentials are encrypted
        for account in all_accounts:
            assert account.access_token != "access_1" and account.access_token != "access_2"
            assert account.refresh_token != "refresh_1" and account.refresh_token != "refresh_2"
            
            # Verify credentials can be decrypted
            decrypted_access = encryption_service.decrypt(account.access_token)
            decrypted_refresh = encryption_service.decrypt(account.refresh_token)
            assert decrypted_access in ["access_1", "access_2"]
            assert decrypted_refresh in ["refresh_1", "refresh_2"]
    
    def test_get_account_returns_none_for_nonexistent_id(self, account_service):
        """Test that get_account returns None for non-existent account ID."""
        # Requirements: 2.2, 2.6
        account = account_service.get_account(999999)
        assert account is None
    
    def test_delete_account_removes_account(self, account_service, encryption_service):
        """Test that delete_account removes account from database."""
        # Requirements: 10.7
        # Create and save account
        account = Account(
            email="test@example.com",
            user_id="user_123",
            access_token=encryption_service.encrypt("access_token"),
            refresh_token=encryption_service.encrypt("refresh_token"),
            plan_name="KIRO FREE",
            plan_tier="",
            credits_total=0.0,
            credits_used=0.0,
            bonus_total=0.0,
            bonus_used=0.0
        )
        account_id = account_service.save_account(account)
        
        # Verify account exists
        retrieved = account_service.get_account(account_id)
        assert retrieved is not None
        
        # Delete account
        result = account_service.delete_account(account_id)
        assert result is True
        
        # Verify account no longer exists
        deleted = account_service.get_account(account_id)
        assert deleted is None
    
    def test_delete_account_returns_false_for_nonexistent_id(self, account_service):
        """Test that delete_account returns False for non-existent account ID."""
        # Requirements: 10.7
        result = account_service.delete_account(999999)
        assert result is False
    
    def test_save_and_retrieve_account_preserves_all_fields(self, account_service, encryption_service):
        """Test that saving and retrieving an account preserves all fields."""
        # Requirements: 1.7, 2.2, 2.6, 10.2
        # Create account with all fields
        metadata = json.dumps({
            "kiro_auth_token_raw": {"accessToken": "token"},
            "kiro_profile_raw": {"name": "Test User"},
            "kiro_usage_raw": {"totalUsage": 10.0}
        })
        
        account = Account(
            email="test@example.com",
            user_id="user_123",
            access_token=encryption_service.encrypt("access_token"),
            refresh_token=encryption_service.encrypt("refresh_token"),
            plan_name="KIRO FREE",
            plan_tier="Q_DEVELOPER_STANDALONE_FREE",
            credits_total=50.0,
            credits_used=10.0,
            bonus_total=500.0,
            bonus_used=50.0,
            metadata=metadata
        )
        
        # Save account
        account_id = account_service.save_account(account)
        
        # Retrieve account
        retrieved = account_service.get_account(account_id)
        
        # Verify all fields are preserved
        assert retrieved.id == account_id
        assert retrieved.email == "test@example.com"
        assert retrieved.user_id == "user_123"
        assert retrieved.plan_name == "KIRO FREE"
        assert retrieved.plan_tier == "Q_DEVELOPER_STANDALONE_FREE"
        assert retrieved.credits_total == 50.0
        assert retrieved.credits_used == 10.0
        assert retrieved.bonus_total == 500.0
        assert retrieved.bonus_used == 50.0
        assert retrieved.metadata == metadata
        assert retrieved.created_at is not None
        assert retrieved.updated_at is not None
