# Document Matcher System

A secure Python system for matching documents to samples based on field values, with support for transitive matching, incremental updates, and comprehensive security features.

## Overview

This system processes documents (already extracted by an LLM into JSON format) and matches them to predefined "samples" representing transaction groups. Documents are matched based on shared field values, with support for:

- **Direct matching**: Documents that directly match sample descriptions
- **Transitive matching**: Documents that match other documents which match samples
- **Weighted scoring**: Strong identifiers (invoice numbers, PO numbers) weighted higher than weak identifiers (company names)
- **Incremental updates**: System recomputes matches when new documents arrive
- **Security features**: Input validation, data encryption, sensitive data masking, rate limiting, and more

## Features

### Core Features
- Document-to-sample matching with weighted scoring
- Transitive matching through document relationships
- Incremental document processing
- JSON schema validation
- Comprehensive error handling

### Security Features
- **Input Validation**: File size limits, JSON depth limits, path traversal protection
- **Data Protection**: Sensitive data masking, field hashing (PBKDF2), encryption at rest (Fernet)
- **Access Control**: API key authentication, role-based access control (RBAC)
- **Resource Management**: Rate limiting, operation timeouts, memory/CPU limits
- **Audit Logging**: Structured security event logging
- **Data Compliance**: Data retention policies, data anonymization (GDPR/CCPA ready)
- **Secure File Operations**: Atomic writes, symlink protection, permission checks

## Architecture

The system is organized into several modules:

### Core Modules
- **`models.py`**: Data models (Document, Sample, MatchResult) with type hints
- **`normalize.py`**: Signal extraction and normalization from JSON documents
- **`scoring.py`**: Weighted scoring engine for document-to-sample and document-to-document matching
- **`matcher.py`**: Main matching engine using graph-based transitive grouping
- **`cli.py`**: Command-line interface with security features

### Security Modules (`doc_matcher/security/`)
- **`validation.py`**: Input validation, file path sanitization, JSON depth limits
- **`masking.py`**: Sensitive data masking and field hashing
- **`storage.py`**: Encryption at rest using Fernet
- **`schemas.py`**: JSON schema validation for documents and samples
- **`config.py`**: Security configuration management
- **`logging.py`**: Structured security event logging
- **`rate_limit.py`**: Rate limiting functionality
- **`resources.py`**: Resource limits and timeout handling
- **`auth.py`**: Authentication and authorization
- **`exceptions.py`**: Secure error handling
- **`retention.py`**: Data retention policies
- **`anonymization.py`**: Data anonymization for compliance

## Installation

### Prerequisites
- Python 3.7 or higher
- pip package manager

### Install Dependencies

1. **Install core dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Install development dependencies (optional, for testing and development):**
   ```bash
   pip install -r requirements-dev.txt
   ```

### Dependencies

**Core Dependencies:**
- `jsonschema>=4.0.0,<5.0.0` - JSON schema validation
- `cryptography>=41.0.0` - Encryption and cryptographic functions

**Development Dependencies:**
- `pytest>=7.0.0` - Testing framework
- `pytest-cov>=4.0.0` - Test coverage
- `black>=23.0.0` - Code formatting
- `mypy>=1.0.0` - Type checking
- `bandit>=1.7.0` - Security linting
- `safety>=2.0.0` - Dependency vulnerability scanning

## Usage

### Command Line Interface

Basic usage:
```bash
python -m doc_matcher.cli --samples examples/samples.json --documents examples/documents.json --output output.json
```

With sensitive data masking:
```bash
python -m doc_matcher.cli --samples examples/samples.json --documents examples/documents.json --output output.json --mask-sensitive
```

With API key authentication:
```bash
python -m doc_matcher.cli --samples examples/samples.json --documents examples/documents.json --output output.json --api-key YOUR_API_KEY
```

**CLI Options:**
- `--samples` (required): Path to JSON file containing sample descriptions
- `--documents` (required): Path to JSON file containing documents
- `--output` (optional): Path to output JSON file (default: `output.json`)
- `--mask-sensitive` (optional): Mask sensitive data in output
- `--api-key` (optional): API key for authentication

### Python API

```python
from doc_matcher.matcher import DocumentMatcher
from doc_matcher.security.config import SecurityConfig
import json

# Load samples
with open('examples/samples.json') as f:
    samples = json.load(f)

# Create matcher with security configuration
config = SecurityConfig()
matcher = DocumentMatcher(samples, security_config=config)

# Add documents incrementally
with open('examples/documents.json') as f:
    documents = json.load(f)

for doc in documents:
    matcher.add_document(doc)

# Get results
results = matcher.get_results_json()
print(json.dumps(results, indent=2))
```

### Test Script

Run the provided test script:
```bash
python test_matcher.py
```

This will:
- Load samples from `examples/samples.json`
- Load documents from `examples/documents.json`
- Process and match documents
- Display results in the console
- Save results to `examples/output.json`

## Testing

### Run All Tests

```bash
python -m pytest tests/ -v
```

### Run Security Tests

```bash
python -m pytest tests/test_security.py -v
```

### Run Specific Test

```bash
python -m pytest tests/test_security.py::test_sensitive_data_masking -v
```

### Run Tests with Coverage

```bash
python -m pytest tests/ --cov=doc_matcher --cov-report=html
```

### Test Coverage

The test suite includes:
- **21 test functions** covering all security features
- Input validation tests (path traversal, file size, JSON depth)
- Data protection tests (masking, hashing, encryption)
- Configuration and schema validation tests
- Resource management tests (rate limiting, timeouts)
- Data management tests (retention, anonymization)
- Integration tests

**Current Test Status:** ✅ 20 passed, 1 skipped (platform-specific)

## Configuration

### Environment Variables

Security features can be configured via environment variables:

```bash
# File limits
export MAX_FILE_SIZE=10485760          # 10MB default
export MAX_JSON_DEPTH=20               # Maximum JSON nesting depth
export MAX_DOCUMENTS=1000              # Maximum documents
export MAX_SAMPLES=100                 # Maximum samples

# Timeouts
export OPERATION_TIMEOUT=300           # 5 minutes default

# Encryption
export ENCRYPTION_KEY=<your-encryption-key>  # Fernet key for encryption

# Authentication
export API_KEY_ADMIN=<admin-key>
export API_KEY_OPERATOR=<operator-key>
export API_KEY_VIEWER=<viewer-key>

# Logging
export LOG_LEVEL=INFO
export LOG_FILE=document_matcher.log
export SECURITY_LOG_FILE=security.log

# Rate limiting
export RATE_LIMIT_REQUESTS=100         # Requests per window
export RATE_LIMIT_WINDOW=60            # Window in seconds

# Allowed directories (comma-separated)
export ALLOWED_DIRECTORIES=/path/to/allowed1,/path/to/allowed2
```

### Generate Encryption Key

To generate a new encryption key:
```python
from doc_matcher.security.storage import EncryptedStorage
key = EncryptedStorage.generate_key()
print(f"ENCRYPTION_KEY={key}")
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

## Security Features

### Input Validation
- File size limits (default: 10MB)
- JSON depth limits (default: 20 levels)
- Path traversal protection
- Symlink protection (Unix systems)
- Schema validation for all inputs

### Data Protection
- **Sensitive Data Masking**: Automatically masks account numbers, SSNs, credit cards, etc.
- **Field Hashing**: PBKDF2 with SHA256 for sensitive field hashing
- **Encryption at Rest**: Fernet encryption for sensitive data files
- **Data Anonymization**: GDPR/CCPA compliant data anonymization

### Access Control
- API key authentication
- Role-based access control (Admin, Operator, Viewer, Auditor)
- Rate limiting per user/API key

### Resource Management
- Memory limits (default: 512MB)
- CPU time limits (default: 300s)
- Operation timeouts
- Request rate limiting

### Audit & Compliance
- Structured security event logging
- Data access logging
- Data retention policies (default: 90 days)
- GDPR/CCPA compliance features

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

### 5. Security-First Design

All security features are:
- Enabled by default
- Configurable via environment variables
- Non-intrusive (work automatically)
- Production-ready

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

5. **Testing**: Comprehensive test suite (already implemented):
   - Unit tests for each module
   - Integration tests with real data
   - Security test coverage

## Example Files

See `examples/` directory for:
- `samples.json`: Sample descriptions
- `documents.json`: Example documents
- `output.json`: Generated output (created after running)

## Quick Start

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run with example data:**
   ```bash
   python -m doc_matcher.cli --samples examples/samples.json --documents examples/documents.json --output my_output.json
   ```

3. **Run tests:**
   ```bash
   python -m pytest tests/ -v
   ```

4. **Check results:**
   ```bash
   cat my_output.json
   ```

## Code Quality

The project includes code quality tools configured in `pyproject.toml`:

- **Black**: Code formatting (`black .`)
- **MyPy**: Type checking (`mypy doc_matcher/`)
- **Bandit**: Security linting (`bandit -r doc_matcher/`)
- **Pytest**: Testing framework
- **Coverage**: Test coverage reporting

## License

This is a coding exercise/assessment solution.
