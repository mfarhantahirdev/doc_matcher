"""
Structured security logging and audit trail.
"""

import logging
import json
from datetime import datetime
from typing import Dict, Any, List, Optional


class SecurityLogger:
    """Structured security event logging."""
    
    def __init__(self, log_file: str = 'security.log'):
        """
        Initialize security logger.
        
        Args:
            log_file: Path to security log file
        """
        self.logger = logging.getLogger('security')
        self.logger.setLevel(logging.INFO)
        
        # Avoid duplicate handlers
        if not self.logger.handlers:
            handler = logging.FileHandler(log_file)
            handler.setFormatter(logging.Formatter(
                '%(asctime)s - %(levelname)s - %(message)s'
            ))
            self.logger.addHandler(handler)
    
    def log_access(
        self,
        user_id: str,
        resource: str,
        action: str,
        success: bool,
        ip_address: Optional[str] = None
    ):
        """
        Log access attempts.
        
        Args:
            user_id: User identifier
            resource: Resource accessed
            action: Action performed
            success: Whether action succeeded
            ip_address: Optional IP address
        """
        event = {
            'timestamp': datetime.utcnow().isoformat(),
            'event_type': 'access',
            'user_id': user_id,
            'resource': resource,
            'action': action,
            'success': success,
            'ip_address': ip_address
        }
        self.logger.info(json.dumps(event))
    
    def log_data_access(
        self,
        user_id: str,
        document_id: str,
        sensitive_fields: List[str]
    ):
        """
        Log access to sensitive data.
        
        Args:
            user_id: User identifier
            document_id: Document identifier
            sensitive_fields: List of sensitive fields accessed
        """
        event = {
            'timestamp': datetime.utcnow().isoformat(),
            'event_type': 'data_access',
            'user_id': user_id,
            'document_id': document_id,
            'sensitive_fields_accessed': sensitive_fields
        }
        self.logger.warning(json.dumps(event))  # Warning level for sensitive access
    
    def log_security_event(
        self,
        event_type: str,
        details: Dict[str, Any],
        severity: str = 'INFO'
    ):
        """
        Log general security event.
        
        Args:
            event_type: Type of security event
            details: Event details
            severity: Log severity level
        """
        event = {
            'timestamp': datetime.utcnow().isoformat(),
            'event_type': event_type,
            **details
        }
        
        log_method = getattr(self.logger, severity.lower(), self.logger.info)
        log_method(json.dumps(event))

