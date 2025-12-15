"""
Scoring engine for document-to-sample and document-to-document matching.
"""

from typing import Dict, Set, Tuple, List
from doc_matcher.models import Document, Sample, SignalType


class ScoringEngine:
    """Calculates weighted match scores between documents and samples."""
    
    # Weights for different signal types (strong identifiers have higher weights)
    SIGNAL_WEIGHTS: Dict[str, float] = {
        SignalType.INVOICE_NUMBER.value: 10.0,
        SignalType.PO_NUMBER.value: 8.0,
        SignalType.CUSTOMER_NUMBER.value: 8.0,
        SignalType.BILL_OF_LADING.value: 8.0,
        SignalType.CHECK_NUMBER.value: 7.0,
        SignalType.PAYMENT_REFERENCE.value: 7.0,
        SignalType.WIRE_REFERENCE.value: 7.0,
        SignalType.INVOICE_DATE.value: 3.0,
        SignalType.INVOICE_AMOUNT.value: 3.0,
        SignalType.CUSTOMER_NAME.value: 1.0,
        SignalType.BUSINESS_NAME.value: 1.0,
        SignalType.COMPANY_NAME.value: 1.0,
    }
    
    # Thresholds
    ANCHOR_THRESHOLD = 10.0  # Minimum score to be an "anchor" document
    LINK_THRESHOLD = 5.0     # Minimum score for document-to-document links
    MATCH_THRESHOLD = 8.0    # Minimum score for direct sample match
    
    def calculate_doc_sample_score(
        self, 
        doc: Document, 
        sample: Sample
    ) -> Tuple[float, List[str]]:
        """
        Calculate weighted match score between document and sample.
        
        Returns:
            Tuple of (score, list of matched signals)
        """
        score = 0.0
        matched_signals = []
        
        # Check each signal type
        for signal_type in SignalType:
            signal_key = signal_type.value
            doc_values = doc.signals.get(signal_key, set())
            sample_values = sample.signals.get(signal_key, set())
            
            if doc_values and sample_values:
                # Check for any overlap
                overlap = doc_values & sample_values
                if overlap:
                    weight = self.SIGNAL_WEIGHTS.get(signal_key, 1.0)
                    score += weight
                    matched_signals.append(f"{signal_key}:{list(overlap)[0]}")
        
        # Bonus: multiple strong field matches
        strong_matches = sum(
            1 for sig in matched_signals 
            if any(strong in sig for strong in [
                "invoice_number", "po_number", "customer_number",
                "bill_of_lading_number", "check_number"
            ])
        )
        if strong_matches >= 2:
            score += 2.0
        
        # Bonus: invoice number + amount + date consistency
        has_invoice = SignalType.INVOICE_NUMBER.value in [s.split(':')[0] for s in matched_signals]
        has_amount = SignalType.INVOICE_AMOUNT.value in [s.split(':')[0] for s in matched_signals]
        has_date = SignalType.INVOICE_DATE.value in [s.split(':')[0] for s in matched_signals]
        if has_invoice and has_amount and has_date:
            score += 3.0
        
        return score, matched_signals
    
    def calculate_doc_doc_score(
        self, 
        doc1: Document, 
        doc2: Document
    ) -> Tuple[float, List[str]]:
        """
        Calculate weighted match score between two documents.
        
        Returns:
            Tuple of (score, list of matched signals)
        """
        score = 0.0
        matched_signals = []
        
        # Check each signal type
        for signal_type in SignalType:
            signal_key = signal_type.value
            doc1_values = doc1.signals.get(signal_key, set())
            doc2_values = doc2.signals.get(signal_key, set())
            
            if doc1_values and doc2_values:
                # Check for any overlap
                overlap = doc1_values & doc2_values
                if overlap:
                    weight = self.SIGNAL_WEIGHTS.get(signal_key, 1.0)
                    score += weight
                    matched_signals.append(f"{signal_key}:{list(overlap)[0]}")
        
        # Bonus for multiple strong matches
        strong_matches = sum(
            1 for sig in matched_signals 
            if any(strong in sig for strong in [
                "invoice_number", "po_number", "customer_number",
                "bill_of_lading_number", "check_number"
            ])
        )
        if strong_matches >= 2:
            score += 2.0
        
        return score, matched_signals
    
    def is_anchor(self, score: float) -> bool:
        """Check if a score qualifies as an anchor match."""
        return score >= self.ANCHOR_THRESHOLD
    
    def is_valid_link(self, score: float) -> bool:
        """Check if a score qualifies as a valid document link."""
        return score >= self.LINK_THRESHOLD
    
    def is_valid_match(self, score: float) -> bool:
        """Check if a score qualifies as a valid sample match."""
        return score >= self.MATCH_THRESHOLD

