"""
Document Matcher System

A system for matching documents to samples based on field values,
with support for transitive matching and incremental updates.
"""

from doc_matcher.matcher import DocumentMatcher
from doc_matcher.models import Document, Sample, MatchResult

__all__ = ['DocumentMatcher', 'Document', 'Sample', 'MatchResult']

