"""
Main matching engine using graph-based transitive grouping.
"""

from typing import Dict, List, Set, Optional, Tuple, Any
from collections import defaultdict
from doc_matcher.models import (
    Document, Sample, DocumentAssignment, MatchResult, SignalType
)
from doc_matcher.normalize import SignalExtractor
from doc_matcher.scoring import ScoringEngine
from doc_matcher.security.config import SecurityConfig
from doc_matcher.security.resources import set_resource_limits, timeout_handler


class DocumentMatcher:
    """
    Matches documents to samples using weighted scoring and transitive grouping.
    """
    
    def __init__(
        self,
        samples: List[Dict[str, Any]],
        config: Optional[SecurityConfig] = None
    ):
        """
        Initialize the matcher with sample descriptions.
        
        Args:
            samples: List of sample description dictionaries
            config: Optional security configuration
        """
        self.config = config or SecurityConfig()
        
        # Validate sample count
        if len(samples) > self.config.max_samples:
            raise ValueError(
                f"Too many samples: {len(samples)} (max: {self.config.max_samples})"
            )
        
        # Set resource limits
        try:
            set_resource_limits(
                memory_mb=512,  # Could come from config
                cpu_time=self.config.operation_timeout
            )
        except Exception:
            # Resource limits may not be available on all systems
            pass
        
        self.extractor = SignalExtractor()
        self.scorer = ScoringEngine()
        
        # Process samples
        self.samples: List[Sample] = []
        for idx, sample_desc in enumerate(samples):
            sample_id = f"S{idx + 1}"
            sample = self.extractor.extract_sample_signals(sample_id, sample_desc)
            self.samples.append(sample)
        
        # Store documents
        self.documents: List[Document] = []
        self.doc_assignments: Dict[str, DocumentAssignment] = {}
        
        # Graph structures for transitive matching
        self.doc_sample_scores: Dict[str, Dict[str, Tuple[float, List[str]]]] = defaultdict(dict)
        self.doc_doc_scores: Dict[str, Dict[str, Tuple[float, List[str]]]] = defaultdict(dict)
    
    def add_document(self, document: Dict[str, Any], doc_id: Optional[str] = None) -> str:
        """
        Add a new document and update all matches.
        
        Args:
            document: The document JSON to add
            doc_id: Optional document ID (auto-generated if not provided)
            
        Returns:
            The document ID
        """
        # Check document limit
        if len(self.documents) >= self.config.max_documents:
            raise ValueError(
                f"Document limit reached: {len(self.documents)} (max: {self.config.max_documents})"
            )
        
        if doc_id is None:
            doc_id = f"D{len(self.documents) + 1}"
        
        # Add timeout protection for document processing
        try:
            with timeout_handler(30):  # 30 second timeout per document
                # Extract signals
                doc = self.extractor.extract_document_signals(doc_id, document)
                self.documents.append(doc)
                
                # Recompute all matches (acceptable for small scale)
                self._recompute_matches()
        except TimeoutError as e:
            # Remove the document if processing timed out
            if len(self.documents) > 0 and self.documents[-1].doc_id == doc_id:
                self.documents.pop()
            raise ValueError(f"Document processing timed out: {e}")
        
        return doc_id
    
    def _recompute_matches(self) -> None:
        """Recompute all document-to-sample and document-to-document scores."""
        # Clear previous scores
        self.doc_sample_scores.clear()
        self.doc_doc_scores.clear()
        
        # Compute document-to-sample scores
        for doc in self.documents:
            for sample in self.samples:
                score, matched_on = self.scorer.calculate_doc_sample_score(doc, sample)
                self.doc_sample_scores[doc.doc_id][sample.sample_id] = (score, matched_on)
        
        # Compute document-to-document scores
        for i, doc1 in enumerate(self.documents):
            for doc2 in self.documents[i + 1:]:
                score, matched_on = self.scorer.calculate_doc_doc_score(doc1, doc2)
                self.doc_doc_scores[doc1.doc_id][doc2.doc_id] = (score, matched_on)
                self.doc_doc_scores[doc2.doc_id][doc1.doc_id] = (score, matched_on)
        
        # Update assignments
        self._update_assignments()
    
    def _update_assignments(self) -> None:
        """Update document assignments using transitive grouping."""
        # Step 1: Identify anchor documents (high-confidence direct matches to samples)
        anchors: Dict[str, str] = {}  # doc_id -> sample_id
        
        for doc in self.documents:
            best_sample = None
            best_score = 0.0
            best_matched_on = []
            
            for sample in self.samples:
                score, matched_on = self.doc_sample_scores[doc.doc_id][sample.sample_id]
                if self.scorer.is_anchor(score) and score > best_score:
                    best_score = score
                    best_sample = sample.sample_id
                    best_matched_on = matched_on
            
            if best_sample:
                anchors[doc.doc_id] = best_sample
        
        # Step 2: Build connected components per sample
        sample_components: Dict[str, Set[str]] = defaultdict(set)
        
        # Start with anchors
        for doc_id, sample_id in anchors.items():
            sample_components[sample_id].add(doc_id)
        
        # Expand via document-to-document links (separate visited per component)
        for sample_id in list(sample_components.keys()):
            component = sample_components[sample_id]
            visited = set()
            to_process = list(component)
            
            while to_process:
                current_doc = to_process.pop()
                if current_doc in visited:
                    continue
                visited.add(current_doc)
                
                # Find all documents linked to current_doc
                for other_doc_id, (score, _) in self.doc_doc_scores[current_doc].items():
                    if self.scorer.is_valid_link(score) and other_doc_id not in visited:
                        component.add(other_doc_id)
                        to_process.append(other_doc_id)
        
        # Step 3: Handle conflicts (documents in multiple components)
        doc_to_samples: Dict[str, List[Tuple[str, float, List[str]]]] = defaultdict(list)
        
        for sample_id, component in sample_components.items():
            for doc_id in component:
                score, matched_on = self.doc_sample_scores[doc_id][sample_id]
                doc_to_samples[doc_id].append((sample_id, score, matched_on))
        
        # Step 4: Assign documents to best sample (resolve conflicts)
        self.doc_assignments.clear()
        
        for doc in self.documents:
            doc_id = doc.doc_id
            
            if doc_id in doc_to_samples:
                # Has candidate samples - choose best
                candidates = doc_to_samples[doc_id]
                # Sort by score descending
                candidates.sort(key=lambda x: x[1], reverse=True)
                best_sample_id, best_score, matched_on = candidates[0]
                
                # Check if there's a clear winner (score difference > 2.0)
                if len(candidates) > 1:
                    second_score = candidates[1][1]
                    if best_score - second_score < 2.0:
                        # Ambiguous - mark as unmatched
                        self.doc_assignments[doc_id] = DocumentAssignment(
                            doc_id=doc_id,
                            sample_id=None,
                            confidence=best_score / 20.0,  # Normalize to 0-1
                            matched_on=matched_on,
                            reason="ambiguous_match"
                        )
                        continue
                
                # Determine if matched directly or via another document
                matched_via = None
                if doc_id not in anchors or anchors[doc_id] != best_sample_id:
                    # Find which document it matched via
                    component = sample_components[best_sample_id]
                    for other_doc_id in component:
                        if other_doc_id != doc_id:
                            score, _ = self.doc_doc_scores[doc_id].get(other_doc_id, (0, []))
                            if self.scorer.is_valid_link(score):
                                matched_via = other_doc_id
                                break
                
                self.doc_assignments[doc_id] = DocumentAssignment(
                    doc_id=doc_id,
                    sample_id=best_sample_id,
                    confidence=min(best_score / 20.0, 1.0),  # Normalize to 0-1
                    matched_on=matched_on,
                    matched_via=matched_via
                )
            else:
                # No match found
                # Check if it has any weak matches
                best_score = 0.0
                best_matched_on = []
                for sample in self.samples:
                    score, matched_on = self.doc_sample_scores[doc_id][sample.sample_id]
                    if score > best_score:
                        best_score = score
                        best_matched_on = matched_on
                
                reason = "no_strong_identifiers"
                if best_score > 0:
                    reason = f"weak_match_only (score: {best_score:.1f})"
                
                self.doc_assignments[doc_id] = DocumentAssignment(
                    doc_id=doc_id,
                    sample_id=None,
                    confidence=0.0,
                    matched_on=best_matched_on if best_matched_on else [],
                    reason=reason
                )
    
    def get_results(self) -> MatchResult:
        """Get the final matching results."""
        # Group by sample
        sample_groups: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        unmatched: List[Dict[str, Any]] = []
        
        for doc in self.documents:
            assignment = self.doc_assignments[doc.doc_id]
            
            doc_output = {
                "doc_id": doc.doc_id,
                "raw_data": doc.raw_data,
                "confidence": assignment.confidence,
                "matched_on": assignment.matched_on,
            }
            
            if assignment.matched_via:
                doc_output["matched_via"] = assignment.matched_via
            
            if assignment.sample_id:
                sample_groups[assignment.sample_id].append(doc_output)
            else:
                doc_output["reason"] = assignment.reason
                unmatched.append(doc_output)
        
        # Build sample results
        sample_results = []
        for sample in self.samples:
            if sample.sample_id in sample_groups:
                sample_results.append({
                    "sample_id": sample.sample_id,
                    "sample_description": sample.description,
                    "documents": sample_groups[sample.sample_id],
                    "document_count": len(sample_groups[sample.sample_id])
                })
        
        return MatchResult(samples=sample_results, unmatched=unmatched)
    
    def get_results_json(self) -> Dict[str, Any]:
        """Get results as a JSON-serializable dictionary."""
        return self.get_results().to_dict()

