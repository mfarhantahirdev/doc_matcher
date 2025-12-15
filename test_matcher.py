"""
Test script for the document matcher.
"""

import json
from doc_matcher.matcher import DocumentMatcher


def main():
    """Test the document matcher with example data."""
    # Load samples
    with open('examples/samples.json', 'r') as f:
        samples = json.load(f)
    
    # Load documents
    with open('examples/documents.json', 'r') as f:
        documents = json.load(f)
    
    print(f"Loaded {len(samples)} samples and {len(documents)} documents")
    print("\nProcessing documents...\n")
    
    # Create matcher
    matcher = DocumentMatcher(samples)
    
    # Add all documents
    for doc in documents:
        matcher.add_document(doc)
    
    # Get results
    results = matcher.get_results_json()
    
    # Print summary
    print("=" * 80)
    print("MATCHING RESULTS")
    print("=" * 80)
    
    print(f"\nMatched Samples: {len(results['samples'])}")
    for sample in results['samples']:
        print(f"\n  {sample['sample_id']}: {sample['document_count']} documents")
        for doc in sample['documents']:
            print(f"    - {doc['doc_id']} (confidence: {doc['confidence']:.2f})")
            if doc.get('matched_on'):
                print(f"      Matched on: {', '.join(doc['matched_on'][:3])}")
            if doc.get('matched_via'):
                print(f"      Matched via: {doc['matched_via']}")
    
    print(f"\nUnmatched Documents: {len(results['unmatched'])}")
    for doc in results['unmatched']:
        print(f"  - {doc['doc_id']}: {doc.get('reason', 'no match')}")
    
    # Save results
    with open('examples/output.json', 'w') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"\nFull results saved to examples/output.json")


if __name__ == '__main__':
    main()

