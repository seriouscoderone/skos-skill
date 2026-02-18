#!/usr/bin/env python3
"""Gate 3: Validate concept files between Phase 3 and Phase 4.

Checks:
  - Every concept in taxonomy.json has a corresponding .md file in concepts/
  - Each file has valid YAML frontmatter with required fields
  - Required sections present (Definition, Key Facts, Navigation)
  - Word count within 400-800 range
  - Navigation links resolve to actual concept files

Usage:
  python scripts/validate_concepts.py <taxonomy.json> <concepts-dir>
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path


def load_json(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_frontmatter(content: str) -> tuple[dict | None, str]:
    """Extract YAML frontmatter and body from markdown content."""
    if not content.startswith("---"):
        return None, content

    end = content.find("---", 3)
    if end == -1:
        return None, content

    fm_text = content[3:end].strip()
    body = content[end + 3:].strip()

    # Simple YAML parser for flat key-value frontmatter
    fm = {}
    for line in fm_text.split("\n"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" in line:
            key, _, value = line.partition(":")
            key = key.strip()
            value = value.strip()
            # Handle arrays: [a, b, c]
            if value.startswith("[") and value.endswith("]"):
                items = value[1:-1]
                if items.strip():
                    fm[key] = [item.strip().strip('"').strip("'") for item in items.split(",")]
                else:
                    fm[key] = []
            else:
                # Strip quotes
                fm[key] = value.strip('"').strip("'")

    return fm, body


def count_words(text: str) -> int:
    """Count words in the body text (excluding frontmatter)."""
    # Remove markdown formatting
    text = re.sub(r"^---.*?---", "", text, flags=re.DOTALL)
    text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    text = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", text)  # links → text
    text = re.sub(r"[#*>`_\-|]", " ", text)
    return len(text.split())


REQUIRED_FM_FIELDS = ["id", "prefLabel", "depth", "broader", "narrower", "related"]
REQUIRED_SECTIONS = ["Definition", "Key Facts", "Navigation"]


def validate_concept_file(
    slug: str,
    file_path: str,
    all_slugs: set[str],
) -> tuple[list[str], list[str]]:
    """Validate a single concept markdown file. Returns (errors, warnings)."""
    errors = []
    warnings = []

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
    except FileNotFoundError:
        errors.append(f"'{slug}': file not found at {file_path}")
        return errors, warnings

    # Frontmatter
    fm, body = parse_frontmatter(content)
    if fm is None:
        errors.append(f"'{slug}': missing YAML frontmatter")
    else:
        for field in REQUIRED_FM_FIELDS:
            if field not in fm:
                errors.append(f"'{slug}': frontmatter missing required field '{field}'")
        if fm.get("id") and fm["id"] != slug:
            errors.append(f"'{slug}': frontmatter id '{fm.get('id')}' does not match filename slug")

    # Required sections
    for section in REQUIRED_SECTIONS:
        pattern = rf"^##\s+{re.escape(section)}"
        if not re.search(pattern, content, re.MULTILINE):
            errors.append(f"'{slug}': missing required section '## {section}'")

    # Word count
    wc = count_words(body)
    if wc < 400:
        errors.append(f"'{slug}': word count {wc} is below minimum 400")
    elif wc > 800:
        errors.append(f"'{slug}': word count {wc} exceeds maximum 800")

    # Navigation links resolve
    link_pattern = re.compile(r"\./([a-z0-9-]+)\.md")
    nav_section = ""
    nav_match = re.search(r"## Navigation\s*\n(.*?)(?:\n## |\Z)", content, re.DOTALL)
    if nav_match:
        nav_section = nav_match.group(1)

    for match in link_pattern.finditer(nav_section):
        linked_slug = match.group(1)
        if linked_slug not in all_slugs:
            errors.append(f"'{slug}': navigation link to '{linked_slug}.md' — concept not in taxonomy")

    return errors, warnings


def main():
    parser = argparse.ArgumentParser(description="Gate 3: Validate concept files")
    parser.add_argument("taxonomy", help="Path to taxonomy.json")
    parser.add_argument("concepts_dir", help="Path to concepts/ directory")
    args = parser.parse_args()

    print("=" * 60)
    print("GATE 3: Concept Files Validation")
    print("=" * 60)

    try:
        data = load_json(args.taxonomy)
    except (json.JSONDecodeError, FileNotFoundError) as e:
        print(f"\nFAIL: Cannot load taxonomy: {e}")
        sys.exit(1)

    concepts = data.get("concepts", {})
    all_slugs = set(concepts.keys())

    if not os.path.isdir(args.concepts_dir):
        print(f"\nFAIL: Concepts directory not found: {args.concepts_dir}")
        sys.exit(1)

    all_errors = []
    all_warnings = []
    missing_files = []
    validated = 0

    for slug in sorted(concepts.keys()):
        file_path = os.path.join(args.concepts_dir, f"{slug}.md")
        if not os.path.isfile(file_path):
            missing_files.append(slug)
            all_errors.append(f"'{slug}': concept file missing ({slug}.md)")
            continue

        errs, warns = validate_concept_file(slug, file_path, all_slugs)
        all_errors.extend(errs)
        all_warnings.extend(warns)
        validated += 1

    # Report
    print(f"\nExpected concept files: {len(concepts)}")
    print(f"Found and validated: {validated}")
    print(f"Missing: {len(missing_files)}")

    if all_warnings:
        print(f"\nWARNINGS ({len(all_warnings)}):")
        for w in all_warnings:
            print(f"  ⚠ {w}")

    if all_errors:
        print(f"\nERRORS ({len(all_errors)}):")
        for e in all_errors:
            print(f"  ✗ {e}")
        print(f"\n{'=' * 60}")
        print("GATE 3: FAIL")
        print(f"{'=' * 60}")
        sys.exit(1)
    else:
        print(f"\n{'=' * 60}")
        print("GATE 3: PASS")
        print(f"{'=' * 60}")
        sys.exit(0)


if __name__ == "__main__":
    main()
