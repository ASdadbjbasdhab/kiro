"""
Encryption service for securing sensitive account credentials.

This module provides Fernet symmetric encryption for encrypting and decrypting
account credentials before storage in the database.
"""

from cryptography.fernet import Fernet


class EncryptionService:
    """
    Service for encrypting and decrypting sensitive data using Fernet symmetric encryption.
    
    Fernet guarantees that a message encrypted using it cannot be manipulated or read
    without the key. It uses 128-bit AES in CBC mode and PKCS7 padding, with HMAC
    using SHA256 for authentication.
    """
    
    def __init__(self, key: bytes):
        """
        Initialize the encryption service with a Fernet key.
        
        Args:
            key: A 32-byte URL-safe base64-encoded key for Fernet encryption.
                 Generate using EncryptionService.generate_key()
        
        Raises:
            ValueError: If the key is invalid or not in the correct format
        """
        self._cipher = Fernet(key)
    
    def encrypt(self, plaintext: str) -> str:
        """
        Encrypt plaintext string and return base64-encoded ciphertext.
        
        Args:
            plaintext: The string to encrypt
        
        Returns:
            Base64-encoded ciphertext as a string
        
        Example:
            >>> service = EncryptionService(EncryptionService.generate_key())
            >>> ciphertext = service.encrypt("my secret data")
            >>> isinstance(ciphertext, str)
            True
        """
        plaintext_bytes = plaintext.encode('utf-8')
        ciphertext_bytes = self._cipher.encrypt(plaintext_bytes)
        return ciphertext_bytes.decode('utf-8')
    
    def decrypt(self, ciphertext: str) -> str:
        """
        Decrypt base64-encoded ciphertext and return plaintext string.
        
        Args:
            ciphertext: Base64-encoded ciphertext string (output from encrypt())
        
        Returns:
            Decrypted plaintext as a string
        
        Raises:
            cryptography.fernet.InvalidToken: If the ciphertext is invalid or tampered with
        
        Example:
            >>> service = EncryptionService(EncryptionService.generate_key())
            >>> ciphertext = service.encrypt("my secret data")
            >>> service.decrypt(ciphertext)
            'my secret data'
        """
        ciphertext_bytes = ciphertext.encode('utf-8')
        plaintext_bytes = self._cipher.decrypt(ciphertext_bytes)
        return plaintext_bytes.decode('utf-8')
    
    @staticmethod
    def generate_key() -> bytes:
        """
        Generate a new Fernet encryption key.
        
        Returns:
            A 32-byte URL-safe base64-encoded key suitable for Fernet encryption
        
        Example:
            >>> key = EncryptionService.generate_key()
            >>> len(key)
            44
            >>> isinstance(key, bytes)
            True
        
        Note:
            Store this key securely (e.g., in an environment variable).
            If the key is lost, encrypted data cannot be recovered.
        """
        return Fernet.generate_key()
