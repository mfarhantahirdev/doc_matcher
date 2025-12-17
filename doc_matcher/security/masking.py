"""
Sensitive data masking and protection.
"""

import re
import hashlib
import os
from typing import Dict, Any, List, Set, Optional


# Define sensitive field patterns
SENSITIVE_FIELDS: Set[str] = {
    'account_number', 'routing_number', 'swift_code', 'account_holder',
    'customer_number', 'customer_id', 'ssn', 'tax_id', 'ein',
    'credit_card', 'card_number', 'cvv', 'pin', 'account_balance',
    'bank_account', 'banking_info', 'account', 'routing', 'swift',
    'beneficiary_bank', 'debit_account', 'bank_name', 'bank_id',
}

SENSITIVE_PATTERNS = [
    r'\b\d{9,17}\b',  # Account numbers (9-17 digits)
    r'\b\d{9}\b',     # Routing numbers (9 digits)
    r'\b[A-Z]{4}[A-Z]{2}[A-Z0-9]{2}[A-Z0-9]{3}\b',  # SWIFT codes
    r'\b\d{3}-\d{2}-\d{4}\b',  # SSN format
    r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b',  # Credit card format
]


def _contains_sensitive_pattern(value: str) -> bool:
    """
    Check if value matches sensitive data patterns.
    
    Args:
        value: String value to check
        
    Returns:
        True if value matches sensitive pattern
    """
    for pattern in SENSITIVE_PATTERNS:
        if re.search(pattern, value):
            return True
    return False


def mask_value(value: Any, mask_char: str = '*') -> str:
    """
    Mask a sensitive value, showing only last 4 characters.
    
    Args:
        value: Value to mask
        mask_char: Character to use for masking
        
    Returns:
        Masked string value
    """
    if not isinstance(value, str):
        value = str(value)
    
    if len(value) <= 4:
        return mask_char * len(value)
    
    # Show last 4 characters, mask the rest
    return mask_char * (len(value) - 4) + value[-4:]


def mask_sensitive_data(
    data: Dict[str, Any],
    mask_char: str = '*'
) -> Dict[str, Any]:
    """
    Recursively mask sensitive fields in data structures.
    
    Args:
        data: Dictionary to mask
        mask_char: Character to use for masking
        
    Returns:
        Dictionary with sensitive data masked
    """
    if not isinstance(data, dict):
        return data
    
    masked = {}
    for key, value in data.items():
        key_lower = key.lower()
        
        # Check if field name indicates sensitive data
        if any(sensitive in key_lower for sensitive in SENSITIVE_FIELDS):
            masked[key] = mask_value(value, mask_char)
        # Check if value matches sensitive patterns
        elif isinstance(value, str) and _contains_sensitive_pattern(value):
            masked[key] = mask_value(value, mask_char)
        elif isinstance(value, dict):
            masked[key] = mask_sensitive_data(value, mask_char)
        elif isinstance(value, list):
            masked[key] = [
                mask_sensitive_data(item, mask_char) if isinstance(item, dict)
                else mask_value(item, mask_char) if isinstance(item, str) and _contains_sensitive_pattern(item)
                else item
                for item in value
            ]
        else:
            masked[key] = value
    
    return masked


def hash_sensitive_field(value: str, salt: Optional[bytes] = None) -> str:
    """
    Hash sensitive fields for storage (one-way).
    
    Args:
        value: Sensitive value to hash
        salt: Optional salt bytes (generates random if not provided)
        
    Returns:
        Hexadecimal hash string
    """
    if salt is None:
        salt = os.urandom(32)  # Generate random salt
    
    return hashlib.pbkdf2_hmac('sha256', value.encode(), salt, 100000).hex()

