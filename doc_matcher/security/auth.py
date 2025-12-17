"""
Authentication and authorization module.
"""

import os
from functools import wraps
from typing import Optional, Callable
from enum import Enum

from doc_matcher.security.exceptions import DocumentMatcherError


class Role(Enum):
    """User roles."""
    ADMIN = "admin"
    OPERATOR = "operator"
    VIEWER = "viewer"
    AUDITOR = "auditor"


class User:
    """User model with authentication."""
    
    def __init__(self, user_id: str, role: Role, api_key: Optional[str] = None):
        """
        Initialize user.
        
        Args:
            user_id: User identifier
            role: User role
            api_key: Optional API key
        """
        self.user_id = user_id
        self.role = role
        self.api_key = api_key
        self.last_access = None


def authenticate_api_key(api_key: str) -> Optional[User]:
    """
    Authenticate user via API key.
    
    Args:
        api_key: API key to authenticate
        
    Returns:
        User object if authenticated, None otherwise
    """
    # In production, use secure key storage (e.g., AWS Secrets Manager, HashiCorp Vault)
    valid_keys = {
        os.getenv('API_KEY_ADMIN'): (Role.ADMIN, 'admin'),
        os.getenv('API_KEY_OPERATOR'): (Role.OPERATOR, 'operator'),
        os.getenv('API_KEY_VIEWER'): (Role.VIEWER, 'viewer'),
    }
    
    # Remove None keys
    valid_keys = {k: v for k, v in valid_keys.items() if k is not None}
    
    if api_key in valid_keys:
        role, user_id = valid_keys[api_key]
        return User(user_id=user_id, role=role, api_key=api_key)
    return None


def require_role(*allowed_roles: Role):
    """
    Decorator to require specific roles.
    
    Args:
        *allowed_roles: Roles that are allowed
        
    Returns:
        Decorator function
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Get user from context (set by authentication middleware)
            user = kwargs.get('user') or getattr(args[0], 'current_user', None)
            
            if not user:
                raise DocumentMatcherError(
                    "Authentication required",
                    user_message="You must be authenticated to access this resource."
                )
            
            if user.role not in allowed_roles:
                raise DocumentMatcherError(
                    "Insufficient permissions",
                    user_message="You do not have permission to perform this action."
                )
            
            return func(*args, **kwargs)
        return wrapper
    return decorator

