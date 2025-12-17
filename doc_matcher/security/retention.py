"""
Data retention policy and cleanup functions.
"""

from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Callable
from doc_matcher.security.config import SecurityConfig


DEFAULT_RETENTION_DAYS = 90


def extract_date_from_document(document: Dict[str, Any]) -> Optional[datetime]:
    """
    Extract date from document for retention policy.
    
    Tries multiple common date fields.
    
    Args:
        document: Document dictionary
        
    Returns:
        Datetime object if date found, None otherwise
    """
    date_fields = [
        'invoice_date', 'date', 'document_date', 'payment_date',
        'remittance_date', 'invoice_details.date', 'order_details.date',
        'purchase_order.date', 'Invoice Date'
    ]
    
    for field in date_fields:
        # Handle nested fields
        if '.' in field:
            parts = field.split('.')
            value = document
            try:
                for part in parts:
                    value = value[part]
            except (KeyError, TypeError):
                continue
        else:
            value = document.get(field)
        
        if value:
            # Try to parse date
            date_str = str(value).strip()
            # Common date formats
            formats = [
                "%Y-%m-%d",
                "%m/%d/%Y",
                "%m-%d-%Y",
                "%d/%m/%Y",
                "%Y/%m/%d",
                "%m/%d/%y",
                "%m-%d-%y",
            ]
            
            for fmt in formats:
                try:
                    return datetime.strptime(date_str, fmt)
                except ValueError:
                    continue
    
    return None


def cleanup_old_data(
    documents: List[Dict[str, Any]],
    retention_days: int = DEFAULT_RETENTION_DAYS,
    date_extractor: Optional[Callable[[Dict[str, Any]], Optional[datetime]]] = None
) -> List[Dict[str, Any]]:
    """
    Remove data older than retention period.
    
    Args:
        documents: List of document dictionaries
        retention_days: Number of days to retain data
        date_extractor: Optional function to extract date from document
                       (uses default if not provided)
        
    Returns:
        Filtered list of documents within retention period
    """
    if date_extractor is None:
        date_extractor = extract_date_from_document
    
    cutoff_date = datetime.utcnow() - timedelta(days=retention_days)
    
    filtered = []
    for doc in documents:
        doc_date = date_extractor(doc)
        
        # If no date found, keep the document (conservative approach)
        if doc_date is None:
            filtered.append(doc)
        elif doc_date >= cutoff_date:
            filtered.append(doc)
        # Otherwise, document is too old and is filtered out
    
    return filtered


def get_retention_stats(
    documents: List[Dict[str, Any]],
    retention_days: int = DEFAULT_RETENTION_DAYS
) -> Dict[str, Any]:
    """
    Get statistics about data retention.
    
    Args:
        documents: List of document dictionaries
        retention_days: Number of days to retain data
        
    Returns:
        Dictionary with retention statistics
    """
    cutoff_date = datetime.utcnow() - timedelta(days=retention_days)
    
    total = len(documents)
    with_dates = 0
    within_retention = 0
    expired = 0
    no_date = 0
    
    for doc in documents:
        doc_date = extract_date_from_document(doc)
        if doc_date is None:
            no_date += 1
        else:
            with_dates += 1
            if doc_date >= cutoff_date:
                within_retention += 1
            else:
                expired += 1
    
    return {
        "total_documents": total,
        "documents_with_dates": with_dates,
        "documents_within_retention": within_retention,
        "expired_documents": expired,
        "documents_without_dates": no_date,
        "retention_days": retention_days,
        "cutoff_date": cutoff_date.isoformat()
    }

