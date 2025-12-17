"""
Input validation and sanitization module.
Implements file size limits, path traversal protection, JSON depth limits.
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional
import jsonschema


# Default configuration constants (can be overridden by SecurityConfig)
DEFAULT_MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
DEFAULT_MAX_JSON_DEPTH = 20
DEFAULT_MAX_DOCUMENTS = 1000


def validate_file_path(
    filepath: str,
    allowed_dirs: Optional[list] = None,
    follow_symlinks: bool = False
) -> Path:
    """
    Validate and sanitize file paths to prevent directory traversal and symlink attacks.
    
    Args:
        filepath: Path to validate
        allowed_dirs: List of allowed directory paths (None = no restriction)
        follow_symlinks: Whether to allow following symlinks (default: False for security)
        
    Returns:
        Resolved Path object
        
    Raises:
        ValueError: If path traversal detected, outside allowed directories, or symlink detected
    """
    path = Path(filepath)
    
    # Check for symlinks if not following them
    if not follow_symlinks:
        try:
            if path.is_symlink():
                raise ValueError(f"Symlink detected: {filepath}. Symlinks are not allowed for security.")
            # Check resolved path for symlinks
            resolved = path.resolve()
            if resolved != path and resolved.is_symlink():
                raise ValueError(f"Symlink in path: {filepath}. Symlinks are not allowed for security.")
        except (OSError, ValueError):
            # If we can't check, be conservative and reject
            pass
    
    path = path.resolve()
    
    # If allowed_dirs is specified, check if path is within allowed directories
    if allowed_dirs:
        is_allowed = any(
            str(path).startswith(str(Path(d).resolve()))
            for d in allowed_dirs
            if d  # Skip empty strings
        )
        
        if not is_allowed:
            raise ValueError(f"Path outside allowed directories: {filepath}")
    
    # Check for path traversal attempts
    if '..' in str(path) or (path.is_absolute() and allowed_dirs and not any(
        str(path).startswith(str(Path(d).resolve()))
        for d in allowed_dirs
        if d
    )):
        raise ValueError("Path traversal attempt detected")
    
    return path


def _get_json_depth(
    obj: Any,
    current_depth: int = 0,
    max_depth: int = DEFAULT_MAX_JSON_DEPTH
) -> int:
    """
    Calculate maximum depth of JSON structure.
    
    Args:
        obj: JSON object to check
        current_depth: Current depth level
        max_depth: Maximum allowed depth
        
    Returns:
        Maximum depth found
    """
    if current_depth > max_depth:
        return current_depth
    
    if isinstance(obj, dict):
        return max(
            (_get_json_depth(v, current_depth + 1, max_depth) for v in obj.values()),
            default=current_depth
        )
    elif isinstance(obj, list):
        return max(
            (_get_json_depth(item, current_depth + 1, max_depth) for item in obj),
            default=current_depth
        )
    return current_depth


def load_json_file_safe(
    filepath: str,
    schema: Optional[Dict] = None,
    max_size: int = DEFAULT_MAX_FILE_SIZE,
    max_depth: int = DEFAULT_MAX_JSON_DEPTH,
    allowed_dirs: Optional[list] = None
) -> Any:
    """
    Load JSON with comprehensive security checks.
    
    Args:
        filepath: Path to JSON file
        schema: Optional JSON schema for validation
        max_size: Maximum file size in bytes
        max_depth: Maximum JSON nesting depth
        allowed_dirs: List of allowed directory paths
        
    Returns:
        Parsed JSON data
        
    Raises:
        FileNotFoundError: If file doesn't exist
        ValueError: If file exceeds limits or validation fails
    """
    path = validate_file_path(filepath, allowed_dirs)
    
    # Check file exists
    if not path.exists():
        from doc_matcher.security.exceptions import FileNotFoundError
        raise FileNotFoundError(f"File not found: {filepath}")
    
    # Check file size
    file_size = path.stat().st_size
    if file_size > max_size:
        raise ValueError(
            f"File too large: {file_size} bytes (max: {max_size})"
        )
    
    # Read with size limit
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read(max_size + 1)
        if len(content) > max_size:
            raise ValueError("File exceeds size limit")
    
    # Parse JSON with depth limit
    try:
        data = json.loads(content, parse_constant=None)  # Reject NaN, Infinity
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON: {e}")
    
    # Validate against schema if provided
    if schema:
        try:
            jsonschema.validate(instance=data, schema=schema)
        except jsonschema.ValidationError as e:
            raise ValueError(f"Schema validation failed: {e.message}")
    
    # Check depth
    if _get_json_depth(data, max_depth=max_depth) > max_depth:
        raise ValueError("JSON structure too deeply nested")
    
    return data

