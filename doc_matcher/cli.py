"""
Command-line interface for the document matcher with security features.
"""

import json
import sys
import os
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
from doc_matcher.matcher import DocumentMatcher
from doc_matcher.security.validation import load_json_file_safe
from doc_matcher.security.exceptions import (
    DocumentMatcherError,
    FileNotFoundError,
    InvalidDataError,
)
from doc_matcher.security.config import SecurityConfig
from doc_matcher.security.logging import SecurityLogger
from doc_matcher.security.masking import mask_sensitive_data
from doc_matcher.security.rate_limit import RateLimiter

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('document_matcher.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


def write_output_safe(filepath: str, data: Dict[str, Any]) -> None:
    """
    Write output file securely using atomic write.
    
    Args:
        filepath: Path to output file
        data: Data to write
    """
    path = Path(filepath)
    
    # Check if file exists and is writable
    if path.exists():
        if not os.access(path, os.W_OK):
            raise PermissionError(f"Cannot write to {filepath}")
    
    # Use atomic write (write to temp, then rename)
    temp_path = path.with_suffix('.tmp')
    
    try:
        # Write to temporary file
        with open(temp_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        # Atomic rename (OS-level operation)
        temp_path.replace(path)
        
    except Exception as e:
        # Clean up temp file on error
        if temp_path.exists():
            temp_path.unlink()
        raise


def main():
    """Main CLI entry point with security."""
    import argparse
    
    # Load security config
    config = SecurityConfig()
    try:
        config.validate()
    except ValueError as e:
        logger.error(f"Invalid security configuration: {e}")
        print(f"Error: Invalid configuration: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Initialize security logger
    security_logger = SecurityLogger(config.security_log_file)
    
    parser = argparse.ArgumentParser(
        description="Match documents to samples based on field values"
    )
    parser.add_argument(
        '--samples',
        type=str,
        required=True,
        help='Path to JSON file containing sample descriptions'
    )
    parser.add_argument(
        '--documents',
        type=str,
        required=True,
        help='Path to JSON file containing documents (or directory with JSON files)'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='output.json',
        help='Path to output JSON file (default: output.json)'
    )
    parser.add_argument(
        '--mask-sensitive',
        action='store_true',
        help='Mask sensitive data in output'
    )
    parser.add_argument(
        '--api-key',
        type=str,
        help='API key for authentication (optional for local use)'
    )
    
    args = parser.parse_args()
    
    # Initialize rate limiter
    rate_limiter = RateLimiter(
        max_requests=config.rate_limit_requests,
        window_seconds=config.rate_limit_window
    )
    
    # Rate limit check (using system identifier)
    identifier = args.api_key or 'system'
    if not rate_limiter.is_allowed(identifier):
        logger.warning(f"Rate limit exceeded for {identifier}")
        print("Error: Rate limit exceeded. Please try again later.", file=sys.stderr)
        sys.exit(1)
    
    try:
        # Load samples with validation
        try:
            samples_data = load_json_file_safe(
                args.samples,
                max_size=config.max_file_size,
                max_depth=config.max_json_depth,
                allowed_dirs=config.allowed_directories if config.allowed_directories else None
            )
            if not isinstance(samples_data, list):
                raise InvalidDataError(
                    "Samples file must contain a JSON array",
                    user_message="Invalid samples file format."
                )
            
            if len(samples_data) > config.max_samples:
                raise InvalidDataError(
                    f"Too many samples: {len(samples_data)} (max: {config.max_samples})",
                    user_message="Too many samples in file."
                )
            
            security_logger.log_access('system', args.samples, 'load_samples', True)
        except (FileNotFoundError, ValueError) as e:
            logger.error(f"Error loading samples: {e}", exc_info=True)
            security_logger.log_access('system', args.samples, 'load_samples', False)
            raise DocumentMatcherError(
                str(e),
                user_message="Error loading samples file."
            )
        
        # Load documents with validation
        try:
            documents_path = Path(args.documents)
            if documents_path.is_file():
                documents_data = load_json_file_safe(
                    args.documents,
                    max_size=config.max_file_size,
                    max_depth=config.max_json_depth,
                    allowed_dirs=config.allowed_directories if config.allowed_directories else None
                )
                if not isinstance(documents_data, list):
                    documents_data = [documents_data]
            elif documents_path.is_dir():
                documents_data = []
                json_files = list(documents_path.glob('*.json'))
                
                if len(json_files) > config.max_documents:
                    raise InvalidDataError(
                        f"Too many document files: {len(json_files)} (max: {config.max_documents})",
                        user_message="Too many document files."
                    )
                
                for json_file in json_files:
                    doc = load_json_file_safe(
                        str(json_file),
                        max_size=config.max_file_size,
                        max_depth=config.max_json_depth,
                        allowed_dirs=config.allowed_directories if config.allowed_directories else None
                    )
                    documents_data.append(doc)
            else:
                raise FileNotFoundError(f"Path does not exist: {args.documents}")
            
            if len(documents_data) > config.max_documents:
                raise InvalidDataError(
                    f"Too many documents: {len(documents_data)} (max: {config.max_documents})",
                    user_message="Too many documents to process."
                )
            
            security_logger.log_access('system', args.documents, 'load_documents', True)
        except (FileNotFoundError, ValueError) as e:
            logger.error(f"Error loading documents: {e}", exc_info=True)
            security_logger.log_access('system', args.documents, 'load_documents', False)
            raise DocumentMatcherError(
                str(e),
                user_message="Error loading documents."
            )
        
        # Process documents
        logger.info(f"Processing {len(samples_data)} samples and {len(documents_data)} documents...")
        matcher = DocumentMatcher(samples_data, config=config)
        
        for doc in documents_data:
            matcher.add_document(doc)
        
        # Get results
        results = matcher.get_results_json()
        
        # Mask sensitive data if requested
        if args.mask_sensitive:
            results = mask_sensitive_data(results)
            logger.info("Sensitive data masked in output")
        
        # Write output securely
        try:
            write_output_safe(args.output, results)
            logger.info(f"Results written to {args.output}")
            security_logger.log_access('system', args.output, 'write_output', True)
        except Exception as e:
            logger.error(f"Error writing output: {e}", exc_info=True)
            security_logger.log_access('system', args.output, 'write_output', False)
            raise DocumentMatcherError(
                str(e),
                user_message="Error writing output file."
            )
    
    except DocumentMatcherError as e:
        print(f"Error: {e.user_message}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        print("An unexpected error occurred. Please check the logs.", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()

