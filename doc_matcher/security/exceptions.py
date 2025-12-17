"""
Secure exception handling with no information disclosure.
"""

from enum import Enum
from typing import Optional


class SecurityLevel(Enum):
    """Logging security levels."""
    PUBLIC = "public"      # Safe for user-facing messages
    INTERNAL = "internal"   # For internal logs only
    SENSITIVE = "sensitive"  # Contains sensitive data


class DocumentMatcherError(Exception):
    """Base exception for document matcher."""
    
    def __init__(
        self,
        message: str,
        user_message: Optional[str] = None,
        security_level: SecurityLevel = SecurityLevel.PUBLIC
    ):
        self.message = message
        self.user_message = user_message or "An error occurred processing your request."
        self.security_level = security_level
        super().__init__(self.user_message)


class FileNotFoundError(DocumentMatcherError):
    """File not found error."""
    pass


class InvalidDataError(DocumentMatcherError):
    """Invalid data error."""
    pass


class SecurityError(DocumentMatcherError):
    """Security-related error."""
    pass

