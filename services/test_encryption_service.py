"""
Unit tests for the EncryptionService class.
"""

import pytest
from hypothesis import given, strategies as st
from cryptography.fernet import InvalidToken
from services.encryption_service import EncryptionService


class TestEncryptionService:
    """Test suite for EncryptionService"""
    
    def test_generate_key_returns_bytes(self):
        """Test that generate_key returns bytes"""
        key = EncryptionService.generate_key()
        assert isinstance(key, bytes)
    
    def test_generate_key_correct_length(self):
        """Test that generated key has correct length (44 bytes base64-encoded)"""
        key = EncryptionService.generate_key()
        assert len(key) == 44
    
    def test_init_with_valid_key(self):
        """Test that EncryptionService can be initialized with a valid key"""
        key = EncryptionService.generate_key()
        service = EncryptionService(key)
        assert service is not None
    
    def test_init_with_invalid_key_raises_error(self):
        """Test that EncryptionService raises error with invalid key"""
        with pytest.raises(Exception):  # Fernet raises ValueError for invalid keys
            EncryptionService(b"invalid_key")
    
    def test_encrypt_returns_string(self):
        """Test that encrypt returns a string"""
        service = EncryptionService(EncryptionService.generate_key())
        ciphertext = service.encrypt("test data")
        assert isinstance(ciphertext, str)
    
    def test_encrypt_produces_different_output(self):
        """Test that encrypting the same plaintext twice produces different ciphertext (due to IV)"""
        service = EncryptionService(EncryptionService.generate_key())
        plaintext = "test data"
        ciphertext1 = service.encrypt(plaintext)
        ciphertext2 = service.encrypt(plaintext)
        # Fernet includes a timestamp, so ciphertexts will be different
        assert ciphertext1 != ciphertext2
    
    def test_decrypt_returns_string(self):
        """Test that decrypt returns a string"""
        service = EncryptionService(EncryptionService.generate_key())
        ciphertext = service.encrypt("test data")
        plaintext = service.decrypt(ciphertext)
        assert isinstance(plaintext, str)
    
    def test_encrypt_decrypt_round_trip(self):
        """Test that encrypting then decrypting returns original plaintext"""
        service = EncryptionService(EncryptionService.generate_key())
        original = "my secret data"
        ciphertext = service.encrypt(original)
        decrypted = service.decrypt(ciphertext)
        assert decrypted == original
    
    def test_encrypt_decrypt_empty_string(self):
        """Test encryption/decryption of empty string"""
        service = EncryptionService(EncryptionService.generate_key())
        original = ""
        ciphertext = service.encrypt(original)
        decrypted = service.decrypt(ciphertext)
        assert decrypted == original
    
    def test_encrypt_decrypt_unicode(self):
        """Test encryption/decryption of unicode characters"""
        service = EncryptionService(EncryptionService.generate_key())
        original = "Hello 世界 🌍"
        ciphertext = service.encrypt(original)
        decrypted = service.decrypt(ciphertext)
        assert decrypted == original
    
    def test_encrypt_decrypt_long_string(self):
        """Test encryption/decryption of long string"""
        service = EncryptionService(EncryptionService.generate_key())
        original = "a" * 10000
        ciphertext = service.encrypt(original)
        decrypted = service.decrypt(ciphertext)
        assert decrypted == original
    
    def test_decrypt_with_wrong_key_raises_error(self):
        """Test that decrypting with wrong key raises InvalidToken error"""
        service1 = EncryptionService(EncryptionService.generate_key())
        service2 = EncryptionService(EncryptionService.generate_key())
        
        ciphertext = service1.encrypt("secret data")
        
        with pytest.raises(InvalidToken):
            service2.decrypt(ciphertext)
    
    def test_decrypt_invalid_ciphertext_raises_error(self):
        """Test that decrypting invalid ciphertext raises InvalidToken error"""
        service = EncryptionService(EncryptionService.generate_key())
        
        with pytest.raises(InvalidToken):
            service.decrypt("not_valid_ciphertext")
    
    def test_multiple_encryptions_all_decrypt_correctly(self):
        """Test that multiple different plaintexts can be encrypted and decrypted"""
        service = EncryptionService(EncryptionService.generate_key())
        
        test_data = [
            "first secret",
            "second secret",
            "third secret with special chars: !@#$%^&*()",
            "数字和中文",
        ]
        
        # Encrypt all
        ciphertexts = [service.encrypt(data) for data in test_data]
        
        # Decrypt all and verify
        for original, ciphertext in zip(test_data, ciphertexts):
            decrypted = service.decrypt(ciphertext)
            assert decrypted == original


class TestEncryptionServiceProperties:
    """Property-based tests for EncryptionService"""
    
    @given(st.text(min_size=1, max_size=1000))
    def test_encryption_round_trip(self, plaintext: str):
        """
        Property 1: Encryption Round-Trip
        **Validates: Requirements 10.5**
        
        For any valid plaintext string, encrypting then decrypting should return 
        the original plaintext. This property ensures that the encryption service 
        correctly preserves data through encryption and decryption cycles.
        """
        service = EncryptionService(EncryptionService.generate_key())
        ciphertext = service.encrypt(plaintext)
        decrypted = service.decrypt(ciphertext)
        assert decrypted == plaintext, f"Round-trip failed: expected {plaintext!r}, got {decrypted!r}"
