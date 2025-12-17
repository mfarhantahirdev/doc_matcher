"""
Encrypted file storage for sensitive data.
"""

import json
import os
from typing import Optional, Dict, Any
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend
import base64


class EncryptedStorage:
    """Encrypted file storage using Fernet symmetric encryption."""
    
    def __init__(self, key: Optional[bytes] = None):
        """
        Initialize encrypted storage.
        
        Args:
            key: Optional encryption key (bytes or base64-encoded string).
                 If None, loads from ENCRYPTION_KEY environment variable.
                 If ENCRYPTION_KEY is a password string, derives key using PBKDF2.
        """
        if key is None:
            key_str = os.getenv('ENCRYPTION_KEY')
            if not key_str:
                raise ValueError("Encryption key not configured. Set ENCRYPTION_KEY environment variable.")
            
            # Try to decode as base64 first (for Fernet keys)
            try:
                key = base64.urlsafe_b64decode(key_str.encode())
                # Validate it's a valid Fernet key (32 bytes)
                if len(key) != 32:
                    raise ValueError("Invalid Fernet key length")
                self.cipher = Fernet(base64.urlsafe_b64encode(key).decode())
            except (ValueError, Exception):
                # If not base64, treat as password and derive key
                key = self._derive_key_from_password(key_str)
                self.cipher = Fernet(key)
        else:
            # If key is provided as bytes, encode it
            if isinstance(key, str):
                key = base64.urlsafe_b64decode(key.encode())
            if len(key) != 32:
                raise ValueError("Fernet key must be 32 bytes")
            self.cipher = Fernet(base64.urlsafe_b64encode(key).decode())
    
    def _derive_key_from_password(self, password: str, salt: Optional[bytes] = None) -> bytes:
        """
        Derive a Fernet key from a password using PBKDF2.
        
        Args:
            password: Password string
            salt: Optional salt (generates random if not provided)
            
        Returns:
            32-byte key suitable for Fernet
        """
        if salt is None:
            salt = os.urandom(16)
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
            backend=default_backend()
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return key
    
    def save_encrypted(self, filepath: str, data: Dict[str, Any]) -> None:
        """
        Save data encrypted to file.
        
        Args:
            filepath: Path to save encrypted data
            data: Dictionary to encrypt and save
        """
        json_str = json.dumps(data, ensure_ascii=False)
        encrypted_data = self.cipher.encrypt(json_str.encode('utf-8'))
        
        with open(filepath, 'wb') as f:
            f.write(encrypted_data)
    
    def load_encrypted(self, filepath: str) -> Dict[str, Any]:
        """
        Load and decrypt data from file.
        
        Args:
            filepath: Path to encrypted file
            
        Returns:
            Decrypted dictionary
        """
        with open(filepath, 'rb') as f:
            encrypted_data = f.read()
        
        try:
            decrypted_data = self.cipher.decrypt(encrypted_data)
            return json.loads(decrypted_data.decode('utf-8'))
        except Exception as e:
            raise ValueError(f"Failed to decrypt file: {e}") from e
    
    @staticmethod
    def generate_key() -> str:
        """
        Generate a new Fernet key.
        
        Returns:
            Base64-encoded key string suitable for ENCRYPTION_KEY
        """
        key = Fernet.generate_key()
        return key.decode()

