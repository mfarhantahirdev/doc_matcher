"""
Security configuration management.
"""

import os
from dataclasses import dataclass, field
from typing import Optional, List
from pathlib import Path


@dataclass
class SecurityConfig:
    """Security configuration."""
    
    # File limits
    max_file_size: int = int(os.getenv('MAX_FILE_SIZE', '10485760'))  # 10MB
    max_json_depth: int = int(os.getenv('MAX_JSON_DEPTH', '20'))
    max_documents: int = int(os.getenv('MAX_DOCUMENTS', '1000'))
    max_samples: int = int(os.getenv('MAX_SAMPLES', '100'))
    
    # Timeouts
    operation_timeout: int = int(os.getenv('OPERATION_TIMEOUT', '300'))
    
    # Encryption
    encryption_key: Optional[str] = os.getenv('ENCRYPTION_KEY')
    
    # Authentication
    api_key_admin: Optional[str] = os.getenv('API_KEY_ADMIN')
    api_key_operator: Optional[str] = os.getenv('API_KEY_OPERATOR')
    api_key_viewer: Optional[str] = os.getenv('API_KEY_VIEWER')
    
    # Logging
    log_level: str = os.getenv('LOG_LEVEL', 'INFO')
    log_file: str = os.getenv('LOG_FILE', 'document_matcher.log')
    security_log_file: str = os.getenv('SECURITY_LOG_FILE', 'security.log')
    
    # Allowed directories
    allowed_directories: List[str] = field(default_factory=lambda: [
        d.strip() for d in os.getenv('ALLOWED_DIRECTORIES', '').split(',')
        if d.strip()
    ])
    
    # Rate limiting
    rate_limit_requests: int = int(os.getenv('RATE_LIMIT_REQUESTS', '100'))
    rate_limit_window: int = int(os.getenv('RATE_LIMIT_WINDOW', '60'))
    
    def validate(self):
        """
        Validate configuration.
        
        Raises:
            ValueError: If configuration is invalid
        """
        if self.max_file_size <= 0:
            raise ValueError("MAX_FILE_SIZE must be positive")
        if self.max_documents <= 0:
            raise ValueError("MAX_DOCUMENTS must be positive")
        if self.max_samples <= 0:
            raise ValueError("MAX_SAMPLES must be positive")
        if self.operation_timeout <= 0:
            raise ValueError("OPERATION_TIMEOUT must be positive")
        # Encryption key validation can be optional for development
        # if not self.encryption_key:
        #     raise ValueError("ENCRYPTION_KEY must be set")

