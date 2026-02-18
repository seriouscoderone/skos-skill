#!/usr/bin/env python3
"""Gate 1: Validate extraction-log.json between Phase 1 and Phase 2.

Checks:
  - JSON schema compliance
  - All source docs in sourceDir are listed in processedDocs
  - Every entry has non-empty prefLabel and definition
  - Minimum concept count met (default: 3)

Usage:
  python scripts/validate_extraction.py <extraction-log.json> <source-dir> [--min-concepts N]
"""

import argparse
import json
import os
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SCHEMA_PATH = SCRIPT_DIR.parent / "references" / "extraction-schema.json"


def load_json(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def validate_schema(data: dict, schema: dict) -> list[str]:
    """Basic structural validation against the schema (no jsonschema dependency)."""
    errors = []
    for field in schema.get("required", []):
        if field not in data:
            errors.append(f"Missing required top-level field: '{field}'")
    if "entries" in data and not isinstance(data["entries"], list):
        errors.append("'entries' must be an array")
    if "processedDocs" in data and not isinstance(data["processedDocs"], list):
        errors.append("'processedDocs' must be an array")
    return errors


def validate_entries(entries: list[dict]) -> list[str]:
    """Check every entry has required fields with non-empty values."""
    errors = []
    for i, entry in enumerate(entries):
        if not entry.get("prefLabel", "").strip():
            errors.append(f"Entry {i}: missing or empty 'prefLabel'")
        if not entry.get("definition", "").strip():
            errors.append(f"Entry {i}: missing or empty 'definition'")
        if not entry.get("sourceRef", "").strip():
            errors.append(f"Entry {i}: missing or empty 'sourceRef'")
    return errors


def validate_coverage(processed_docs: list[str], source_dir: str) -> list[str]:
    """Check that all docs in source_dir appear in processedDocs."""
    errors = []
    if not os.path.isdir(source_dir):
        errors.append(f"Source directory not found: {source_dir}")
        return errors

    source_files = sorted(
        f for f in os.listdir(source_dir)
        if os.path.isfile(os.path.join(source_dir, f))
        and not f.startswith(".")
    )
    processed_set = set(processed_docs)

    for sf in source_files:
        if sf not in processed_set:
            errors.append(f"Source doc not processed: '{sf}'")

    return errors


def validate_duplicates(entries: list[dict]) -> list[str]:
    """Warn on duplicate prefLabels (case-insensitive)."""
    warnings = []
    seen = {}
    for i, entry in enumerate(entries):
        label = entry.get("prefLabel", "").strip().lower()
        if label in seen:
            warnings.append(
                f"Duplicate prefLabel '{entry['prefLabel']}' at entries {seen[label]} and {i}"
            )
        else:
            seen[label] = i
    return warnings


def main():
    parser = argparse.ArgumentParser(description="Gate 1: Validate extraction log")
    parser.add_argument("extraction_log", help="Path to extraction-log.json")
    parser.add_argument("source_dir", help="Path to source documents directory")
    parser.add_argument(
        "--min-concepts", type=int, default=3,
        help="Minimum number of extracted concepts (default: 3)"
    )
    args = parser.parse_args()

    print("=" * 60)
    print("GATE 1: Extraction Validation")
    print("=" * 60)

    # Load files
    try:
        data = load_json(args.extraction_log)
    except (json.JSONDecodeError, FileNotFoundError) as e:
        print(f"\nFAIL: Cannot load extraction log: {e}")
        sys.exit(1)

    try:
        schema = load_json(str(SCHEMA_PATH))
    except (json.JSONDecodeError, FileNotFoundError):
        schema = {"required": ["schemeTitle", "sourceDir", "processedDocs", "entries"]}

    errors = []
    warnings = []

    # Schema validation
    errors.extend(validate_schema(data, schema))

    if not errors:
        entries = data.get("entries", [])
        processed = data.get("processedDocs", [])
        source_dir = args.source_dir

        # Entry validation
        errors.extend(validate_entries(entries))

        # Coverage check
        errors.extend(validate_coverage(processed, source_dir))

        # Minimum concept count
        if len(entries) < args.min_concepts:
            errors.append(
                f"Only {len(entries)} concepts extracted (minimum: {args.min_concepts})"
            )

        # Duplicate check
        warnings.extend(validate_duplicates(entries))

    # Report
    print(f"\nScheme title: {data.get('schemeTitle', '(unknown)')}")
    print(f"Processed docs: {len(data.get('processedDocs', []))}")
    print(f"Extracted concepts: {len(data.get('entries', []))}")

    if warnings:
        print(f"\nWARNINGS ({len(warnings)}):")
        for w in warnings:
            print(f"  ⚠ {w}")

    if errors:
        print(f"\nERRORS ({len(errors)}):")
        for e in errors:
            print(f"  ✗ {e}")
        print(f"\n{'=' * 60}")
        print("GATE 1: FAIL")
        print(f"{'=' * 60}")
        sys.exit(1)
    else:
        print(f"\n{'=' * 60}")
        print("GATE 1: PASS")
        print(f"{'=' * 60}")
        sys.exit(0)


if __name__ == "__main__":
    main()
