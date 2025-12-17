"""
Security module for document matcher system.
Provides input validation, data masking, authentication, and other security features.
"""

from doc_matcher.security.exceptions import (
    DocumentMatcherError,
    FileNotFoundError,
    InvalidDataError,
    SecurityError,
    SecurityLevel,
)
from doc_matcher.security.validation import (
    validate_file_path,
    load_json_file_safe,
    _get_json_depth,
)
from doc_matcher.security.masking import (
    mask_sensitive_data,
    mask_value,
    hash_sensitive_field,
)
from doc_matcher.security.storage import EncryptedStorage
from doc_matcher.security.schemas import (
    DOCUMENT_SCHEMA,
    SAMPLE_SCHEMA,
    validate_document,
    validate_sample,
)
from doc_matcher.security.retention import (
    cleanup_old_data,
    extract_date_from_document,
    get_retention_stats,
)
from doc_matcher.security.anonymization import (
    anonymize_document,
    anonymize_documents,
    anonymize_email,
    anonymize_phone,
    anonymize_string,
)
from doc_matcher.security.config import SecurityConfig
from doc_matcher.security.logging import SecurityLogger
from doc_matcher.security.rate_limit import RateLimiter
from doc_matcher.security.resources import (
    set_resource_limits,
    timeout_handler,
)
from doc_matcher.security.auth import (
    Role,
    User,
    authenticate_api_key,
    require_role,
)

__all__ = [
    'DocumentMatcherError',
    'FileNotFoundError',
    'InvalidDataError',
    'SecurityError',
    'SecurityLevel',
    'validate_file_path',
    'load_json_file_safe',
    '_get_json_depth',
    'mask_sensitive_data',
    'mask_value',
    'hash_sensitive_field',
    'EncryptedStorage',
    'DOCUMENT_SCHEMA',
    'SAMPLE_SCHEMA',
    'validate_document',
    'validate_sample',
    'cleanup_old_data',
    'extract_date_from_document',
    'get_retention_stats',
    'anonymize_document',
    'anonymize_documents',
    'anonymize_email',
    'anonymize_phone',
    'anonymize_string',
    'SecurityConfig',
    'SecurityLogger',
    'RateLimiter',
    'set_resource_limits',
    'timeout_handler',
    'Role',
    'User',
    'authenticate_api_key',
    'require_role',
]

