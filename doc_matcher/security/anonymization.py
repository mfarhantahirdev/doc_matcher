"""
Data anonymization for testing and analytics.
"""

import hashlib
from typing import Dict, Any, List, Set


# Fields that should be anonymized
PII_FIELDS: Set[str] = {
    'name', 'customer_name', 'customer_info.name',
    'email', 'customer_info.email', 'purchasing.email',
    'phone', 'phone_number', 'customer_info.phone',
    'address', 'customer_info.address', 'business_address',
    'company_name', 'business_name', 'vendor_info.company',
    'account_holder', 'beneficiary.name',
}


def anonymize_string(value: str, prefix: str = "Anon") -> str:
    """
    Anonymize a string value using hash.
    
    Args:
        value: String to anonymize
        prefix: Prefix for anonymized value
        
    Returns:
        Anonymized string
    """
    if not value:
        return value
    
    # Create hash of the value
    hash_value = hashlib.sha256(value.encode()).hexdigest()[:8]
    return f"{prefix}_{hash_value}"


def anonymize_email(email: str) -> str:
    """
    Anonymize an email address.
    
    Args:
        email: Email address to anonymize
        
    Returns:
        Anonymized email
    """
    if not email or '@' not in email:
        return email
    
    # Extract domain
    local, domain = email.split('@', 1)
    hash_local = hashlib.sha256(local.encode()).hexdigest()[:8]
    return f"user_{hash_local}@example.com"


def anonymize_phone(phone: str) -> str:
    """
    Anonymize a phone number.
    
    Args:
        phone: Phone number to anonymize
        
    Returns:
        Anonymized phone number
    """
    if not phone:
        return phone
    
    # Keep format but replace digits
    hash_value = hashlib.sha256(phone.encode()).hexdigest()[:10]
    # Format as phone number
    return f"({hash_value[:3]}) {hash_value[3:6]}-{hash_value[6:]}"


def anonymize_document(document: Dict[str, Any]) -> Dict[str, Any]:
    """
    Anonymize document for testing/analytics.
    
    Args:
        document: Document dictionary to anonymize
        
    Returns:
        Anonymized document dictionary
    """
    anonymized = document.copy()
    
    # Anonymize top-level PII fields
    for field in ['name', 'customer_name', 'email', 'phone', 'phone_number', 
                  'address', 'company_name', 'business_name']:
        if field in anonymized and isinstance(anonymized[field], str):
            if 'email' in field.lower():
                anonymized[field] = anonymize_email(anonymized[field])
            elif 'phone' in field.lower():
                anonymized[field] = anonymize_phone(anonymized[field])
            else:
                anonymized[field] = anonymize_string(anonymized[field], "Customer")
    
    # Anonymize nested customer_info
    if 'customer_info' in anonymized and isinstance(anonymized['customer_info'], dict):
        customer_info = anonymized['customer_info'].copy()
        if 'name' in customer_info:
            customer_info['name'] = anonymize_string(customer_info.get('name', ''), "Customer")
        if 'email' in customer_info:
            customer_info['email'] = anonymize_email(customer_info.get('email', ''))
        if 'phone' in customer_info:
            customer_info['phone'] = anonymize_phone(customer_info.get('phone', ''))
        if 'address' in customer_info:
            customer_info['address'] = anonymize_string(customer_info.get('address', ''), "Address")
        anonymized['customer_info'] = customer_info
    
    # Anonymize nested purchasing info
    if 'purchasing' in anonymized and isinstance(anonymized['purchasing'], dict):
        purchasing = anonymized['purchasing'].copy()
        if 'company_name' in purchasing:
            purchasing['company_name'] = anonymize_string(purchasing.get('company_name', ''), "Company")
        if 'email' in purchasing:
            purchasing['email'] = anonymize_email(purchasing.get('email', ''))
        anonymized['purchasing'] = purchasing
    
    # Anonymize vendor_info
    if 'vendor_info' in anonymized and isinstance(anonymized['vendor_info'], dict):
        vendor_info = anonymized['vendor_info'].copy()
        if 'company' in vendor_info:
            vendor_info['company'] = anonymize_string(vendor_info.get('company', ''), "Vendor")
        anonymized['vendor_info'] = vendor_info
    
    # Anonymize business_address
    if 'business_address' in anonymized and isinstance(anonymized['business_address'], dict):
        business_address = anonymized['business_address'].copy()
        for key in business_address:
            if isinstance(business_address[key], str):
                business_address[key] = anonymize_string(business_address[key], "Address")
        anonymized['business_address'] = business_address
    
    # Anonymize customer field in nested structures
    if 'customer' in anonymized and isinstance(anonymized['customer'], dict):
        customer = anonymized['customer'].copy()
        if 'name' in customer:
            customer['name'] = anonymize_string(customer.get('name', ''), "Customer")
        if 'company' in customer:
            customer['company'] = anonymize_string(customer.get('company', ''), "Company")
        anonymized['customer'] = customer
    
    return anonymized


def anonymize_documents(documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Anonymize a list of documents.
    
    Args:
        documents: List of document dictionaries
        
    Returns:
        List of anonymized document dictionaries
    """
    return [anonymize_document(doc) for doc in documents]

