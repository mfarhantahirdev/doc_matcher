# Document Matcher System

A Python system for matching documents to samples based on field values, with support for transitive matching and incremental updates.

## Overview

This system processes documents (already extracted by an LLM into JSON format) and matches them to predefined "samples" representing transaction groups. Documents are matched based on shared field values, with support for:

- **Direct matching**: Documents that directly match sample descriptions
- **Transitive matching**: Documents that match other documents which match samples
- **Weighted scoring**: Strong identifiers (invoice numbers, PO numbers) weighted higher than weak identifiers (company names)
- **Incremental updates**: System recomputes matches when new documents arrive

## Architecture

The system is organized into several modules:

- **`models.py`**: Data models (Document, Sample, MatchResult) with type hints
- **`normalize.py`**: Signal extraction and normalization from JSON documents
- **`scoring.py`**: Weighted scoring engine for document-to-sample and document-to-document matching
- **`matcher.py`**: Main matching engine using graph-based transitive grouping
- **`cli.py`**: Command-line interface

## Key Design Decisions

### 1. Signal Extraction & Normalization

Documents and samples are normalized into a canonical set of "signals" (invoice_number, po_number, customer_number, etc.). This handles:
- Different key names across schemas (e.g., "Invoice Number" vs "invoice_number")
- Nested JSON structures
- Formatting differences (dates, amounts, strings)

### 2. Weighted Scoring

Different signal types have different weights:
- **Strong identifiers** (weight 8-10): invoice_number, po_number, customer_number, bill_of_lading_number
- **Medium identifiers** (weight 7): check_number, payment_reference, wire_reference
- **Weak identifiers** (weight 1-3): customer_name, business_name, company_name, dates, amounts

This prevents false matches from common company names while allowing strong matches on unique identifiers.

### 3. Transitive Grouping

The system builds connected components:
1. Identifies "anchor" documents (high-confidence direct matches to samples)
2. Expands components via document-to-document links
3. Resolves conflicts when documents could match multiple samples

### 4. Incremental Updates

For the expected scale (<100 documents, ~20 samples), the system performs a full recomputation when new documents arrive. This is:
- Deterministic and easy to reason about
- Acceptable performance for small scale
- Avoids complex incremental graph maintenance

## Usage

### Command Line

```bash
python -m doc_matcher.cli --samples examples/samples.json --documents examples/documents.json --output output.json
```

### Python API

```python
from doc_matcher import DocumentMatcher
import json

# Load samples
with open('examples/samples.json') as f:
    samples = json.load(f)

# Create matcher
matcher = DocumentMatcher(samples)

# Add documents incrementally
with open('examples/documents.json') as f:
    documents = json.load(f)

for doc in documents:
    matcher.add_document(doc)

# Get results
results = matcher.get_results_json()
print(json.dumps(results, indent=2))
```

## Output Format

The output JSON contains:

```json
{
  "samples": [
    {
      "sample_id": "S1",
      "sample_description": {...},
      "documents": [
        {
          "doc_id": "D1",
          "raw_data": {...},
          "confidence": 0.65,
          "matched_on": ["invoice_number:202449", "invoice_date:2022-05-02"],
          "matched_via": null
        },
        {
          "doc_id": "D2",
          "raw_data": {...},
          "confidence": 0.0,
          "matched_on": ["po_number:lm10391"],
          "matched_via": "D1"
        }
      ],
      "document_count": 2
    }
  ],
  "unmatched": [
    {
      "doc_id": "D3",
      "raw_data": {...},
      "confidence": 0.0,
      "matched_on": [],
      "reason": "no_strong_identifiers"
    }
  ]
}
```

## Tradeoffs & Limitations

### Current Limitations

1. **Schema Coverage**: The key alias map covers common patterns but may miss edge cases. In production, this would need:
   - Machine learning to learn key mappings
   - User feedback to improve extraction
   - More comprehensive alias database

2. **Normalization**: Current normalization is basic:
   - Date parsing handles common formats but may miss edge cases
   - Amount normalization may not handle all currency formats
   - String normalization removes all punctuation (may be too aggressive)

3. **Scoring Thresholds**: Fixed thresholds (ANCHOR_THRESHOLD=10.0, LINK_THRESHOLD=5.0) may need tuning:
   - Could be learned from labeled data
   - Could be adaptive based on document type
   - Could use confidence intervals

4. **Conflict Resolution**: Simple "highest score wins" may not always be correct:
   - Could use additional context
   - Could mark as ambiguous for human review
   - Could use ensemble methods

5. **Scale**: Full recomputation works for <100 documents but won't scale:
   - Would need incremental graph updates
   - Would need indexing (e.g., signal→document inverted index)
   - Would need distributed processing for large scale

### Production Considerations

For a production system, consider:

1. **Entity Resolution**: More sophisticated matching using:
   - Fuzzy string matching (Levenshtein distance)
   - Semantic similarity (embeddings)
   - Historical matching patterns

2. **Confidence Calibration**: Better confidence scores using:
   - Machine learning models
   - Calibration on held-out data
   - Uncertainty quantification

3. **Human-in-the-Loop**: Support for:
   - Manual corrections
   - Feedback learning
   - Ambiguity flagging

4. **Monitoring & Observability**:
   - Match quality metrics
   - Edge case detection
   - Performance monitoring

5. **Testing**: More comprehensive test suite:
   - Unit tests for each module
   - Integration tests with real data
   - Edge case coverage

## Example

See `examples/` directory for:
- `samples.json`: Sample descriptions
- `documents.json`: Example documents
- `output.json`: Generated output

Run the test script:

```bash
python test_matcher.py
```

## Requirements

- Python 3.7+
- No external dependencies (uses only standard library)

## License

This is a coding exercise/assessment solution.

