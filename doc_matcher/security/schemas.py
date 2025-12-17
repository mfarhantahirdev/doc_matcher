"""
JSON schemas for document and sample validation.
"""

from typing import Dict, Any, Optional, Tuple

DOCUMENT_SCHEMA = {
    "type": "object",
    "properties": {
        "invoice_number": {"type": "string", "maxLength": 100},
        "invoice_date": {"type": "string"},
        "invoice_amount": {"type": ["string", "number"]},
        "invoice_details": {
            "type": "object",
            "properties": {
                "number": {"type": "string", "maxLength": 100},
                "date": {"type": "string"},
                "invoice_number": {"type": "string", "maxLength": 100},
                "po_number": {"type": "string", "maxLength": 100},
            },
            "additionalProperties": True
        },
        "customer_info": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "maxLength": 200},
                "email": {"type": "string", "maxLength": 200},
                "business_name": {"type": "string", "maxLength": 200},
                "address": {"type": "string", "maxLength": 500},
                "phone": {"type": "string", "maxLength": 50},
                "customer_number": {"type": "string", "maxLength": 100},
            },
            "additionalProperties": True
        },
        "customer_name": {"type": "string", "maxLength": 200},
        "customer_number": {"type": "string", "maxLength": 100},
        "po_number": {"type": "string", "maxLength": 100},
        "purchase_order": {
            "type": "object",
            "properties": {
                "po_number": {"type": "string", "maxLength": 100},
                "date": {"type": "string"},
            },
            "additionalProperties": True
        },
        "payment_details": {
            "type": "object",
            "properties": {
                "invoice_number": {"type": "string", "maxLength": 100},
                "amount_paid": {"type": ["string", "number"]},
                "payment_method": {"type": "string", "maxLength": 50},
            },
            "additionalProperties": True
        },
        "financial_summary": {
            "type": "object",
            "properties": {
                "total_amount": {"type": ["string", "number"]},
                "balance_due": {"type": ["string", "number"]},
            },
            "additionalProperties": True
        },
        "bill_of_lading_number": {"type": "string", "maxLength": 100},
        "check_number": {"type": "string", "maxLength": 100},
        "account_number": {"type": "string", "maxLength": 100},
        "routing_number": {"type": "string", "maxLength": 100},
    },
    "required": [],
    "additionalProperties": True
}

SAMPLE_SCHEMA = {
    "type": "object",
    "properties": {
        "Customer Name": {"type": "string", "maxLength": 200},
        "Customer #": {"type": "string", "maxLength": 100},
        "Invoice Number": {"type": "string", "maxLength": 100},
        "Invoice Amount": {"type": ["string", "number"]},
        "Invoice Date": {"type": "string"},
        "Comments": {"type": "string", "maxLength": 1000},
    },
    "required": [],
    "additionalProperties": True
}

SAMPLES_ARRAY_SCHEMA = {
    "type": "array",
    "items": SAMPLE_SCHEMA,
    "minItems": 0,
    "maxItems": 1000
}

DOCUMENTS_ARRAY_SCHEMA = {
    "type": "array",
    "items": DOCUMENT_SCHEMA,
    "minItems": 0,
    "maxItems": 1000
}


def validate_document(document: Dict[str, Any], schema: Optional[Dict] = None) -> Tuple[bool, Optional[str]]:
    """
    Validate document against schema.
    
    Args:
        document: Document dictionary to validate
        schema: Optional schema (uses DOCUMENT_SCHEMA if not provided)
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    import jsonschema
    from doc_matcher.security.exceptions import InvalidDataError
    
    if schema is None:
        schema = DOCUMENT_SCHEMA
    
    try:
        jsonschema.validate(instance=document, schema=schema)
        return True, None
    except jsonschema.ValidationError as e:
        return False, f"Schema validation failed: {e.message}"
    except Exception as e:
        return False, f"Validation error: {str(e)}"


def validate_sample(sample: Dict[str, Any]) -> tuple[bool, Optional[str]]:
    """
    Validate sample against schema.
    
    Args:
        sample: Sample dictionary to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    return validate_document(sample, SAMPLE_SCHEMA)

