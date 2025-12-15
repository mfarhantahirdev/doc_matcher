"""
Data models for the document matching system.
"""

from typing import Dict, List, Set, Optional, Any
from dataclasses import dataclass, field
from enum import Enum


class SignalType(str, Enum):
    """Types of matching signals with different weights."""
    INVOICE_NUMBER = "invoice_number"
    PO_NUMBER = "po_number"
    CUSTOMER_NUMBER = "customer_number"
    BILL_OF_LADING = "bill_of_lading_number"
    CHECK_NUMBER = "check_number"
    PAYMENT_REFERENCE = "payment_reference"
    WIRE_REFERENCE = "wire_reference"
    INVOICE_DATE = "invoice_date"
    INVOICE_AMOUNT = "invoice_amount"
    CUSTOMER_NAME = "customer_name"
    BUSINESS_NAME = "business_name"
    COMPANY_NAME = "company_name"


@dataclass
class Document:
    """Represents a document with extracted signals."""
    doc_id: str
    raw_data: Dict[str, Any]
    signals: Dict[str, Set[str]] = field(default_factory=dict)
    
    def get_all_signal_values(self) -> Set[str]:
        """Get all signal values from this document."""
        all_values = set()
        for signal_values in self.signals.values():
            all_values.update(signal_values)
        return all_values


@dataclass
class Sample:
    """Represents a sample with its description and extracted signals."""
    sample_id: str
    description: Dict[str, Any]
    signals: Dict[str, Set[str]] = field(default_factory=dict)
    
    def get_all_signal_values(self) -> Set[str]:
        """Get all signal values from this sample."""
        all_values = set()
        for signal_values in self.signals.values():
            all_values.update(signal_values)
        return all_values


@dataclass
class DocumentAssignment:
    """Represents a document's assignment to a sample."""
    doc_id: str
    sample_id: Optional[str]
    confidence: float
    matched_on: List[str] = field(default_factory=list)
    matched_via: Optional[str] = None  # If matched via another document
    reason: Optional[str] = None  # For unmatched documents


@dataclass
class MatchResult:
    """Final matching result containing all assignments."""
    samples: List[Dict[str, Any]] = field(default_factory=list)
    unmatched: List[Dict[str, Any]] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "samples": self.samples,
            "unmatched": self.unmatched
        }

