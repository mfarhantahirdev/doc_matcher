"""
Security tests for document matcher.
"""

import pytest
import json
import tempfile
import os
from pathlib import Path
from doc_matcher.security.validation import (
    load_json_file_safe,
    validate_file_path,
    _get_json_depth,
)
from doc_matcher.security.masking import (
    mask_sensitive_data,
    mask_value,
)
from doc_matcher.security.exceptions import (
    DocumentMatcherError,
    FileNotFoundError,
    InvalidDataError,
    SecurityError,
)
from doc_matcher.security.config import SecurityConfig
from doc_matcher.security.rate_limit import RateLimiter
from doc_matcher.security.resources import timeout_handler


def test_path_traversal_protection():
    """Test protection against path traversal."""
    # Test path outside allowed directories
    with pytest.raises(ValueError, match="Path outside allowed directories|Path traversal"):
        validate_file_path('../../../etc/passwd', ['/allowed'])


def test_file_size_limit():
    """Test file size limit enforcement."""
    config = SecurityConfig(max_file_size=100)  # 100 bytes limit
    
    # Create a temporary file larger than limit
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        f.write(json.dumps({'data': 'x' * 200}))  # 200+ bytes
        temp_path = f.name
    
    try:
        with pytest.raises(ValueError, match="too large"):
            load_json_file_safe(
                temp_path,
                max_size=config.max_file_size
            )
    finally:
        os.unlink(temp_path)


def test_json_depth_limit():
    """Test JSON depth limit enforcement."""
    # Create deeply nested JSON (25 levels deep)
    # Build it programmatically to avoid syntax errors
    deep_json = 'deep'
    for letter in 'zyxwvutsrqponmlkjihgfedcba':
        deep_json = {letter: deep_json}
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(deep_json, f)
        temp_path = f.name
    
    try:
        with pytest.raises(ValueError, match="too deeply nested"):
            load_json_file_safe(
                temp_path,
                max_depth=10
            )
    finally:
        os.unlink(temp_path)


def test_sensitive_data_masking():
    """Test sensitive data masking."""
    data = {
        "account_number": "1234567890",
        "routing_number": "987654321",
        "customer_name": "John Doe",
        "nested": {
            "swift_code": "ABCDEF12",
            "account_balance": "10000.00"
        }
    }
    masked = mask_sensitive_data(data)
    
    # 10 digits: show last 4, mask first 6
    assert masked["account_number"] == "******7890"
    # 9 digits: show last 4, mask first 5
    assert masked["routing_number"] == "*****4321"
    assert masked["customer_name"] == "John Doe"  # Not sensitive
    # 8 chars: show last 4, mask first 4
    assert masked["nested"]["swift_code"] == "****EF12"
    # Amount "10000.00" (8 chars): show last 4, mask first 4
    assert masked["nested"]["account_balance"] == "****0.00"


def test_mask_value():
    """Test value masking function."""
    # 10 digits: show last 4, mask first 6
    assert mask_value("1234567890") == "******7890"
    # 3 digits: mask all
    assert mask_value("123") == "***"
    # 2 digits: mask all
    assert mask_value("12") == "**"


def test_invalid_json():
    """Test handling of invalid JSON."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        f.write("invalid json {")
        temp_path = f.name
    
    try:
        with pytest.raises(ValueError, match="Invalid JSON"):
            load_json_file_safe(temp_path)
    finally:
        os.unlink(temp_path)


def test_rate_limiter():
    """Test rate limiting functionality."""
    limiter = RateLimiter(max_requests=2, window_seconds=60)
    
    # First two requests should be allowed
    assert limiter.is_allowed("user1") is True
    assert limiter.is_allowed("user1") is True
    
    # Third request should be blocked
    assert limiter.is_allowed("user1") is False
    
    # Different user should still be allowed
    assert limiter.is_allowed("user2") is True


def test_security_config_validation():
    """Test security configuration validation."""
    # Valid config
    config = SecurityConfig(
        max_file_size=1000,
        max_documents=100,
        max_samples=50
    )
    config.validate()  # Should not raise
    
    # Invalid config
    with pytest.raises(ValueError):
        config = SecurityConfig(max_file_size=-1)
        config.validate()


def test_json_depth_calculation():
    """Test JSON depth calculation."""
    shallow = {"a": {"b": "c"}}
    assert _get_json_depth(shallow) == 2
    
    deep = {"a": {"b": {"c": {"d": {"e": "f"}}}}}
    assert _get_json_depth(deep) == 5
    
    # List adds 1 level, dict inside adds 1, list inside adds 1, dict inside adds 1
    # [0] -> dict -> list -> dict = 4 levels
    list_nested = [{"a": [{"b": "c"}]}]
    assert _get_json_depth(list_nested) == 4


def test_timeout_handler():
    """Test timeout handler (basic test, may not work on Windows)."""
    import time
    
    # Test that normal operation works
    with timeout_handler(5):
        time.sleep(0.1)  # Should complete fine
    
    # Note: Testing actual timeout is tricky and platform-dependent
    # This is a basic smoke test


# Tests for encryption at rest
def test_encrypted_storage():
    """Test encrypted storage functionality."""
    from doc_matcher.security.storage import EncryptedStorage
    
    # Generate a key using the static method
    key = EncryptedStorage.generate_key()
    
    # Create storage with key
    storage = EncryptedStorage(key=key)
    
    # Create storage with key
    storage = EncryptedStorage(key=key)
    
    # Test data
    test_data = {"invoice_number": "12345", "amount": 1000.50}
    
    # Save encrypted
    with tempfile.NamedTemporaryFile(delete=False, suffix='.enc') as f:
        temp_path = f.name
    
    try:
        storage.save_encrypted(temp_path, test_data)
        
        # Verify file is encrypted (not plain JSON)
        with open(temp_path, 'rb') as f:
            encrypted_content = f.read()
            assert b'{"invoice_number"' not in encrypted_content
        
        # Load and decrypt
        loaded_data = storage.load_encrypted(temp_path)
        assert loaded_data == test_data
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def test_encrypted_storage_password():
    """Test encrypted storage with password."""
    from doc_matcher.security.storage import EncryptedStorage
    
    # Use password instead of key
    os.environ['ENCRYPTION_KEY'] = 'test_password_123'
    
    try:
        storage = EncryptedStorage()
        
        test_data = {"test": "data"}
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.enc') as f:
            temp_path = f.name
        
        try:
            storage.save_encrypted(temp_path, test_data)
            loaded_data = storage.load_encrypted(temp_path)
            assert loaded_data == test_data
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    finally:
        if 'ENCRYPTION_KEY' in os.environ:
            del os.environ['ENCRYPTION_KEY']


# Tests for schema validation
def test_schema_validation():
    """Test document schema validation."""
    from doc_matcher.security.schemas import validate_document, DOCUMENT_SCHEMA
    
    # Valid document
    valid_doc = {
        "invoice_number": "12345",
        "invoice_date": "2024-01-01",
        "customer_info": {
            "name": "John Doe",
            "email": "john@example.com"
        }
    }
    is_valid, error = validate_document(valid_doc)
    assert is_valid is True
    assert error is None
    
    # Invalid document (string too long)
    invalid_doc = {
        "invoice_number": "x" * 200  # Exceeds maxLength
    }
    is_valid, error = validate_document(invalid_doc)
    assert is_valid is False
    assert error is not None


def test_sample_schema_validation():
    """Test sample schema validation."""
    from doc_matcher.security.schemas import validate_sample
    
    # Valid sample
    valid_sample = {
        "Customer Name": "Test Company",
        "Invoice Number": "INV-001",
        "Invoice Amount": "1000.00"
    }
    is_valid, error = validate_sample(valid_sample)
    assert is_valid is True


# Tests for hash sensitive fields
def test_hash_sensitive_field():
    """Test hashing of sensitive fields."""
    from doc_matcher.security.masking import hash_sensitive_field
    
    value = "1234567890"
    hash1 = hash_sensitive_field(value)
    hash2 = hash_sensitive_field(value)  # Different salt
    
    # Hashes should be different (due to different salts)
    assert hash1 != hash2
    
    # But both should be valid hex strings
    assert len(hash1) == 64  # SHA256 hex = 64 chars
    assert len(hash2) == 64
    
    # Same value with same salt should produce same hash
    import os
    salt = os.urandom(32)
    hash3 = hash_sensitive_field(value, salt)
    hash4 = hash_sensitive_field(value, salt)
    assert hash3 == hash4


# Tests for data retention
def test_data_retention():
    """Test data retention policy."""
    from doc_matcher.security.retention import (
        cleanup_old_data,
        extract_date_from_document,
        get_retention_stats
    )
    from datetime import datetime, timedelta
    
    # Create test documents
    old_date = (datetime.utcnow() - timedelta(days=100)).strftime("%Y-%m-%d")
    recent_date = (datetime.utcnow() - timedelta(days=30)).strftime("%Y-%m-%d")
    
    documents = [
        {"invoice_date": old_date, "invoice_number": "OLD-001"},
        {"invoice_date": recent_date, "invoice_number": "RECENT-001"},
        {"invoice_number": "NO-DATE-001"},  # No date
    ]
    
    # Test cleanup
    filtered = cleanup_old_data(documents, retention_days=90)
    assert len(filtered) == 2  # Recent and no-date should remain
    
    # Test stats
    stats = get_retention_stats(documents, retention_days=90)
    assert stats["total_documents"] == 3
    assert stats["expired_documents"] == 1
    assert stats["documents_within_retention"] == 1


def test_extract_date_from_document():
    """Test date extraction from documents."""
    from doc_matcher.security.retention import extract_date_from_document
    
    # Test various date formats
    doc1 = {"invoice_date": "2024-01-01"}
    date1 = extract_date_from_document(doc1)
    assert date1 is not None
    assert date1.year == 2024
    
    doc2 = {"date": "01/15/2024"}
    date2 = extract_date_from_document(doc2)
    assert date2 is not None
    
    doc3 = {"invoice_number": "123"}  # No date
    date3 = extract_date_from_document(doc3)
    assert date3 is None


# Tests for data anonymization
def test_data_anonymization():
    """Test data anonymization."""
    from doc_matcher.security.anonymization import (
        anonymize_document,
        anonymize_email,
        anonymize_phone,
        anonymize_string
    )
    
    # Test email anonymization
    email = "john.doe@example.com"
    anonymized_email = anonymize_email(email)
    assert "@example.com" in anonymized_email
    assert "john.doe" not in anonymized_email
    assert anonymized_email.startswith("user_")
    
    # Test phone anonymization
    phone = "(555) 123-4567"
    anonymized_phone = anonymize_phone(phone)
    assert anonymized_phone != phone
    assert "(" in anonymized_phone or len(anonymized_phone) > 0
    
    # Test string anonymization
    name = "John Doe"
    anonymized_name = anonymize_string(name, "Customer")
    assert anonymized_name != name
    assert anonymized_name.startswith("Customer_")
    
    # Test full document anonymization
    document = {
        "customer_name": "John Doe",
        "email": "john@example.com",
        "phone": "(555) 123-4567",
        "customer_info": {
            "name": "Jane Smith",
            "email": "jane@example.com"
        },
        "invoice_number": "12345"  # Should not be anonymized
    }
    
    anonymized = anonymize_document(document)
    assert anonymized["customer_name"] != "John Doe"
    assert anonymized["email"] != "john@example.com"
    assert anonymized["invoice_number"] == "12345"  # Not PII
    assert anonymized["customer_info"]["name"] != "Jane Smith"


# Tests for symlink protection
def test_symlink_protection():
    """Test symlink protection (Unix only)."""
    import platform
    
    if platform.system() == 'Windows':
        pytest.skip("Symlink tests not applicable on Windows")
    
    from doc_matcher.security.validation import validate_file_path
    
    # Create a temporary file
    with tempfile.NamedTemporaryFile(delete=False) as f:
        temp_file = f.name
        f.write(b"test content")
    
    try:
        # Create a symlink
        symlink_path = temp_file + "_link"
        try:
            os.symlink(temp_file, symlink_path)
            
            # Should reject symlink by default
            with pytest.raises(ValueError, match="Symlink"):
                validate_file_path(symlink_path, follow_symlinks=False)
            
            # Should allow if follow_symlinks=True
            result = validate_file_path(symlink_path, follow_symlinks=True)
            assert result is not None
        finally:
            if os.path.exists(symlink_path):
                os.unlink(symlink_path)
    finally:
        if os.path.exists(temp_file):
            os.unlink(temp_file)


# Tests for JSON injection protection
def test_json_injection_protection():
    """Test protection against JSON injection."""
    from doc_matcher.security.validation import load_json_file_safe
    
    # Test with potentially malicious JSON
    malicious_json = {
        "__proto__": {"isAdmin": True},
        "constructor": {"prototype": {"isAdmin": True}}
    }
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(malicious_json, f)
        temp_path = f.name
    
    try:
        # Should load safely (Python's json module handles this)
        data = load_json_file_safe(temp_path)
        # The malicious properties should be present but not affect Python objects
        assert "__proto__" in data or "constructor" in data
    finally:
        os.unlink(temp_path)


# Integration tests
def test_security_integration():
    """Test integration of multiple security features."""
    from doc_matcher.security.validation import load_json_file_safe
    from doc_matcher.security.masking import mask_sensitive_data
    from doc_matcher.security.schemas import validate_document
    
    # Create a document with sensitive data
    document = {
        "invoice_number": "INV-001",
        "account_number": "1234567890",
        "customer_info": {
            "name": "John Doe",
            "email": "john@example.com"
        }
    }
    
    # Validate schema
    is_valid, error = validate_document(document)
    assert is_valid is True
    
    # Mask sensitive data
    masked = mask_sensitive_data(document)
    # 10 digits: show last 4, mask first 6
    assert masked["account_number"] == "******7890"
    assert masked["invoice_number"] == "INV-001"  # Not sensitive

