"""
Document Matcher System

This module provides functionality to match documents to samples based on
shared field values, with support for transitive matching and incremental updates.
"""

from typing import Dict, List, Set, Optional, Any, Tuple
from collections import defaultdict
from datetime import datetime
import json


class DocumentMatcher:
    """
    Matches documents to samples based on shared field values.
    Supports transitive matching where documents can be grouped if they
    share values with other documents in the same sample.
    """
    
    def __init__(self, samples: List[Dict[str, Any]]):
        """
        Initialize the matcher with sample descriptions.
        
        Args:
            samples: List of sample description dictionaries
        """
        self.samples = samples
        self.documents: List[Dict[str, Any]] = []
        self.document_to_sample: Dict[int, Optional[int]] = {}  # doc_idx -> sample_idx or None
        self.document_matches: Dict[int, Set[int]] = defaultdict(set)  # doc_idx -> set of matching doc_indices
        
        # Pre-process samples: flatten and extract all values
        self.sample_values: List[Set[str]] = []
        for sample in samples:
            values = self._extract_all_values(sample)
            self.sample_values.append(values)
    
    def _extract_all_values(self, obj: Any, prefix: str = "") -> Set[str]:
        """
        Recursively extract all values from a nested dictionary/object.
        Normalizes values to strings and filters out empty/None values.
        
        Args:
            obj: The object to extract values from
            prefix: Current key prefix for nested structures
            
        Returns:
            Set of all non-empty string values found
        """
        values = set()
        
        if isinstance(obj, dict):
            for key, value in obj.items():
                new_prefix = f"{prefix}.{key}" if prefix else key
                values.update(self._extract_all_values(value, new_prefix))
        elif isinstance(obj, list):
            for item in obj:
                values.update(self._extract_all_values(item, prefix))
        elif obj is not None:
            # Convert to string and normalize
            str_value = str(obj).strip()
            if str_value and str_value.lower() not in ['none', 'null', '']:
                # Normalize: remove common formatting, lowercase for comparison
                normalized = self._normalize_value(str_value)
                if normalized:
                    values.add(normalized)
        
        return values
    
    def _normalize_value(self, value: str) -> str:
        """
        Normalize a value for matching by removing common formatting.
        
        Args:
            value: The value to normalize
            
        Returns:
            Normalized value string
        """
        # Remove common formatting characters
        value = value.replace(',', '').replace('$', '').replace(' ', '').lower()
        # Remove leading zeros from numbers (but keep the number)
        if value.isdigit():
            value = str(int(value))
        return value
    
    def _calculate_match_score(self, doc_values: Set[str], sample_values: Set[str]) -> float:
        """
        Calculate a match score between document values and sample values.
        Uses Jaccard similarity with weighting for exact matches.
        
        Args:
            doc_values: Set of values from the document
            sample_values: Set of values from the sample
            
        Returns:
            Match score between 0 and 1
        """
        if not doc_values or not sample_values:
            return 0.0
        
        intersection = doc_values & sample_values
        union = doc_values | sample_values
        
        if not union:
            return 0.0
        
        # Jaccard similarity
        jaccard = len(intersection) / len(union)
        
        # Boost score if there are multiple matches (stronger evidence)
        match_ratio = len(intersection) / min(len(doc_values), len(sample_values))
        
        # Weighted combination
        score = 0.7 * jaccard + 0.3 * match_ratio
        
        return score
    
    def _documents_match(self, doc1_values: Set[str], doc2_values: Set[str]) -> bool:
        """
        Determine if two documents match based on shared values.
        
        Args:
            doc1_values: Values from first document
            doc2_values: Values from second document
            
        Returns:
            True if documents match, False otherwise
        """
        if not doc1_values or not doc2_values:
            return False
        
        intersection = doc1_values & doc2_values
        
        # Documents match if they share at least one value
        # (can be adjusted based on requirements)
        return len(intersection) > 0
    
    def add_document(self, document: Dict[str, Any]) -> int:
        """
        Add a new document and update matches.
        
        Args:
            document: The document JSON to add
            
        Returns:
            Index of the added document
        """
        doc_idx = len(self.documents)
        self.documents.append(document)
        self.document_to_sample[doc_idx] = None
        
        # Extract values for this document
        doc_values = self._extract_all_values(document)
        
        # Find matches with existing documents
        for existing_idx, existing_doc in enumerate(self.documents[:-1]):
            existing_values = self._extract_all_values(existing_doc)
            if self._documents_match(doc_values, existing_values):
                self.document_matches[doc_idx].add(existing_idx)
                self.document_matches[existing_idx].add(doc_idx)
        
        # Update sample assignments
        self._update_sample_assignments()
        
        return doc_idx
    
    def _update_sample_assignments(self) -> None:
        """
        Update sample assignments for all documents based on:
        1. Direct matches to samples
        2. Transitive matches through other documents
        """
        # Reset all assignments
        for doc_idx in self.document_to_sample:
            self.document_to_sample[doc_idx] = None
        
        # Find all connected components (groups of documents that match each other)
        visited = set()
        components: List[Set[int]] = []
        
        for doc_idx in range(len(self.documents)):
            if doc_idx not in visited:
                component = self._find_connected_component(doc_idx, visited)
                components.append(component)
        
        # For each component, find the best matching sample
        for component in components:
            best_sample = self._find_best_sample_for_component(component)
            if best_sample is not None:
                for doc_idx in component:
                    self.document_to_sample[doc_idx] = best_sample
    
    def _find_connected_component(self, start_idx: int, visited: Set[int]) -> Set[int]:
        """
        Find all documents connected to the starting document through matches.
        Uses DFS to find connected components.
        
        Args:
            start_idx: Starting document index
            visited: Set of visited document indices
            
        Returns:
            Set of document indices in the connected component
        """
        component = set()
        stack = [start_idx]
        
        while stack:
            doc_idx = stack.pop()
            if doc_idx in visited:
                continue
            
            visited.add(doc_idx)
            component.add(doc_idx)
            
            # Add all matching documents to the stack
            for matching_idx in self.document_matches[doc_idx]:
                if matching_idx not in visited:
                    stack.append(matching_idx)
        
        return component
    
    def _find_best_sample_for_component(self, component: Set[int]) -> Optional[int]:
        """
        Find the best matching sample for a component of documents.
        
        Args:
            component: Set of document indices in the component
            
        Returns:
            Best matching sample index, or None if no good match
        """
        if not component:
            return None
        
        # Collect all values from all documents in the component
        component_values = set()
        for doc_idx in component:
            doc_values = self._extract_all_values(self.documents[doc_idx])
            component_values.update(doc_values)
        
        # Find the sample with the best match score
        best_sample = None
        best_score = 0.5  # Minimum threshold for matching
        
        for sample_idx, sample_values in enumerate(self.sample_values):
            score = self._calculate_match_score(component_values, sample_values)
            if score > best_score:
                best_score = score
                best_sample = sample_idx
        
        return best_sample
    
    def get_grouped_documents(self) -> Dict[Optional[int], List[Dict[str, Any]]]:
        """
        Get documents grouped by their assigned sample.
        
        Returns:
            Dictionary mapping sample index (or None for unmatched) to list of documents
        """
        grouped: Dict[Optional[int], List[Dict[str, Any]]] = defaultdict(list)
        
        for doc_idx, sample_idx in self.document_to_sample.items():
            grouped[sample_idx].append(self.documents[doc_idx])
        
        return dict(grouped)
    
    def get_results_json(self) -> Dict[str, Any]:
        """
        Get results in JSON format suitable for output.
        
        Returns:
            Dictionary with sample assignments and document groupings
        """
        grouped = self.get_grouped_documents()
        
        results = {
            "samples": {},
            "unmatched_documents": []
        }
        
        for sample_idx, documents in grouped.items():
            if sample_idx is None:
                results["unmatched_documents"] = documents
            else:
                sample_key = f"Sample {sample_idx + 1}"
                results["samples"][sample_key] = {
                    "sample_index": sample_idx,
                    "sample_description": self.samples[sample_idx],
                    "documents": documents,
                    "document_count": len(documents)
                }
        
        return results

