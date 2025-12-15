"""
Normalization and signal extraction from documents and samples.
"""

from typing import Dict, Set, Any, List, Optional
import re
from datetime import datetime
from doc_matcher.models import Document, Sample, SignalType


class SignalExtractor:
    """Extracts and normalizes signals from JSON documents."""
    
    # Key aliases for finding signals in different document schemas
    KEY_ALIASES: Dict[SignalType, List[List[str]]] = {
        SignalType.INVOICE_NUMBER: [
            ["Invoice Number"],  # Sample description format
            ["invoice_number"],
            ["invoice_details", "number"],
            ["invoice_details", "invoice_number"],
            ["payment_details", "invoice_number"],
            ["payment_reference"],
            ["invoices", "*", "invoice_number"],
            ["document_id"],
        ],
        SignalType.PO_NUMBER: [
            ["po_number"],
            ["invoice_details", "po_number"],  # PO number in invoice details
            ["purchase_order", "po_number"],
            ["order_details", "po_number"],
            ["purchase_order_number"],
            ["purchase_order", "number"],
            ["contact_information", "purchase_order"],
            ["purchase_order"],  # Direct purchase_order field
        ],
        SignalType.CUSTOMER_NUMBER: [
            ["Customer #"],  # Sample description format
            ["customer_number"],
            ["customer_#"],
            ["customer_info", "customer_number"],
            ["customer_id"],
            ["purchasing", "customer_reference"],
            ["purchasing", "customer_reference_number"],
        ],
        SignalType.BILL_OF_LADING: [
            ["bill_of_lading_number"],
            ["document_details", "bill_of_lading_number"],
            ["bill_of_lading"],  # Alternative key name
        ],
        SignalType.CHECK_NUMBER: [
            ["check_number"],
            ["payment", "check_number"],
        ],
        SignalType.PAYMENT_REFERENCE: [
            ["payment_reference"],
            ["payment_to"],
            ["received_from"],
        ],
        SignalType.WIRE_REFERENCE: [
            ["reference_number"],
            ["transfer_reference"],
            ["transaction_number"],
            ["purchase_order", "reference_number"],  # Reference in PO context
        ],
        SignalType.INVOICE_DATE: [
            ["Invoice Date"],  # Sample description format
            ["invoice_date"],
            ["invoice_details", "date"],
            ["invoice_details", "invoice_date"],
            ["document_date"],
            ["date"],
        ],
        SignalType.INVOICE_AMOUNT: [
            ["Invoice Amount"],  # Sample description format
            ["invoice_amount"],
            ["total_amount"],
            ["financial_details", "total_amount"],
            ["financial", "total_amount"],
            ["balance_due"],
            ["amount_paid"],
            ["payment_details", "amount_paid"],
        ],
        SignalType.CUSTOMER_NAME: [
            ["Customer Name"],  # Sample description format
            ["customer_name"],
            ["customer_info", "name"],
            ["customer", "name"],
            ["purchasing", "company_name"],
        ],
        SignalType.BUSINESS_NAME: [
            ["business_name"],
            ["customer_info", "business_name"],
            ["customer", "company"],
        ],
        SignalType.COMPANY_NAME: [
            ["company_name"],
            ["vendor_info", "company"],
            ["supplier", "company_name"],
            ["supplier_details", "company_name"],
            ["shipper_name"],
            ["consignee_name"],
        ],
    }
    
    @staticmethod
    def normalize_string(value: str) -> str:
        """Normalize a string value for matching."""
        # Remove common formatting (dashes, spaces, etc.)
        value = re.sub(r'[^\w]', '', value.lower())
        # For pure numeric strings, we have two normalization strategies:
        # 1. Remove leading zeros: "019854" -> "19854"
        # 2. Keep as-is for matching: "019854" stays "019854" (but "019854" without leading zero becomes "19854")
        # We'll remove leading zeros to handle cases like "019854" matching "19854"
        # But we need to be careful: "9019854" should NOT match "019854" (they're different)
        if value.isdigit():
            # Remove leading zeros but keep at least one digit
            normalized = value.lstrip('0') or '0'
            # Also keep the original if it's different (for fuzzy matching later)
            # For now, just use the version without leading zeros
            return normalized
        return value
    
    @staticmethod
    def normalize_date(date_str: str) -> Optional[str]:
        """Normalize date to YYYY-MM-DD format."""
        if not date_str:
            return None
        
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
        
        date_str_clean = date_str.strip()
        for fmt in formats:
            try:
                dt = datetime.strptime(date_str_clean, fmt)
                return dt.strftime("%Y-%m-%d")
            except ValueError:
                continue
        
        # If no format matches, try to extract year-month-day pattern
        match = re.search(r'(\d{4})[-\/](\d{1,2})[-\/](\d{1,2})', date_str_clean)
        if match:
            year, month, day = match.groups()
            try:
                dt = datetime(int(year), int(month), int(day))
                return dt.strftime("%Y-%m-%d")
            except ValueError:
                pass
        
        return None
    
    @staticmethod
    def normalize_amount(amount_str: str) -> Optional[str]:
        """Normalize amount to decimal string."""
        if not amount_str:
            return None
        
        # Remove currency symbols, commas, spaces
        cleaned = re.sub(r'[^\d.]', '', str(amount_str))
        if not cleaned:
            return None
        
        try:
            # Convert to float and back to string to normalize
            amount = float(cleaned)
            return f"{amount:.2f}"
        except ValueError:
            return None
    
    def extract_value_by_path(self, data: Any, path: List[str]) -> List[Any]:
        """Extract values from nested dict using path (supports wildcard *)."""
        if not path:
            return []
        
        # If data is not a dict or list, we can't traverse further
        if not isinstance(data, (dict, list)):
            return []
        
        key = path[0]
        remaining = path[1:]
        
        if key == "*":
            # Wildcard: iterate over all items if it's a list
            results = []
            if isinstance(data, list):
                for item in data:
                    if remaining:
                        results.extend(self.extract_value_by_path(item, remaining))
                    else:
                        results.append(item)
            elif isinstance(data, dict):
                for value in data.values():
                    if remaining:
                        results.extend(self.extract_value_by_path(value, remaining))
                    else:
                        results.append(value)
            return results
        elif not isinstance(data, dict) or key not in data:
            return []
        else:
            value = data[key]
            if not remaining:
                return [value] if value is not None else []
            else:
                if isinstance(value, dict):
                    return self.extract_value_by_path(value, remaining)
                elif isinstance(value, list):
                    results = []
                    for item in value:
                        results.extend(self.extract_value_by_path(item, remaining))
                    return results
                else:
                    return []
    
    def extract_signal(self, data: Dict[str, Any], signal_type: SignalType) -> Set[str]:
        """Extract normalized values for a specific signal type."""
        values = set()
        
        # Try all aliases for this signal type
        for path in self.KEY_ALIASES.get(signal_type, []):
            extracted = self.extract_value_by_path(data, path)
            for value in extracted:
                if value is None:
                    continue
                
                # Normalize based on signal type
                if signal_type == SignalType.INVOICE_DATE:
                    normalized = self.normalize_date(str(value))
                    if normalized:
                        values.add(normalized)
                elif signal_type == SignalType.INVOICE_AMOUNT:
                    normalized = self.normalize_amount(str(value))
                    if normalized:
                        values.add(normalized)
                else:
                    normalized = self.normalize_string(str(value))
                    if normalized:
                        values.add(normalized)
        
        return values
    
    def extract_all_signals(self, data: Dict[str, Any]) -> Dict[str, Set[str]]:
        """Extract all signals from a document or sample."""
        signals = {}
        for signal_type in SignalType:
            signal_values = self.extract_signal(data, signal_type)
            if signal_values:
                signals[signal_type.value] = signal_values
        return signals
    
    def extract_document_signals(self, doc_id: str, raw_data: Dict[str, Any]) -> Document:
        """Create a Document with extracted signals."""
        signals = self.extract_all_signals(raw_data)
        return Document(doc_id=doc_id, raw_data=raw_data, signals=signals)
    
    def extract_sample_signals(self, sample_id: str, description: Dict[str, Any]) -> Sample:
        """Create a Sample with extracted signals."""
        signals = self.extract_all_signals(description)
        return Sample(sample_id=sample_id, description=description, signals=signals)

