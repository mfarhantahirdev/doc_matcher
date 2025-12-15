"""
Command-line interface for the document matcher.
"""

import json
import sys
from pathlib import Path
from typing import Dict, List, Any
from doc_matcher.matcher import DocumentMatcher


def load_json_file(filepath: str) -> Any:
    """Load JSON from a file."""
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def main():
    """Main CLI entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Match documents to samples based on field values"
    )
    parser.add_argument(
        '--samples',
        type=str,
        required=True,
        help='Path to JSON file containing sample descriptions'
    )
    parser.add_argument(
        '--documents',
        type=str,
        required=True,
        help='Path to JSON file containing documents (or directory with JSON files)'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='output.json',
        help='Path to output JSON file (default: output.json)'
    )
    
    args = parser.parse_args()
    
    # Load samples
    try:
        samples_data = load_json_file(args.samples)
        if not isinstance(samples_data, list):
            print(f"Error: Samples file must contain a JSON array", file=sys.stderr)
            sys.exit(1)
    except Exception as e:
        print(f"Error loading samples: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Load documents
    try:
        documents_path = Path(args.documents)
        if documents_path.is_file():
            # Single JSON file (array of documents)
            documents_data = load_json_file(args.documents)
            if not isinstance(documents_data, list):
                documents_data = [documents_data]
        elif documents_path.is_dir():
            # Directory of JSON files
            documents_data = []
            for json_file in documents_path.glob('*.json'):
                doc = load_json_file(str(json_file))
                documents_data.append(doc)
        else:
            print(f"Error: Documents path does not exist: {args.documents}", file=sys.stderr)
            sys.exit(1)
    except Exception as e:
        print(f"Error loading documents: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Create matcher and process documents
    print(f"Processing {len(samples_data)} samples and {len(documents_data)} documents...")
    matcher = DocumentMatcher(samples_data)
    
    for doc in documents_data:
        matcher.add_document(doc)
    
    # Get results
    results = matcher.get_results_json()
    
    # Write output
    try:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"Results written to {args.output}")
    except Exception as e:
        print(f"Error writing output: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()

