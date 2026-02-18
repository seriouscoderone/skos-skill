#!/usr/bin/env python3
"""Gate 2: Validate taxonomy.json between Phase 2 and Phase 3.

Checks:
  - JSON schema compliance
  - No orphan concepts (every non-top concept has at least one broader)
  - No cycles in broader chains
  - Bidirectional link consistency (broader ↔ narrower, related is symmetric)
  - Depth values consistent with hierarchy position
  - topConcepts match concepts with depth=0 and empty broader
  - conceptCount matches actual count
  - Depth distribution balance (warns if heavily skewed)
  - No concept is both broader and related to the same target

Usage:
  python scripts/validate_taxonomy.py <taxonomy.json>
"""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SCHEMA_PATH = SCRIPT_DIR.parent / "references" / "taxonomy-schema.json"


def load_json(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def validate_schema(data: dict, schema: dict) -> list[str]:
    """Basic structural validation."""
    errors = []
    for field in schema.get("required", []):
        if field not in data:
            errors.append(f"Missing required top-level field: '{field}'")

    cs = data.get("conceptScheme", {})
    for field in ["id", "title", "description", "created", "sourceDocCount", "conceptCount"]:
        if field not in cs:
            errors.append(f"conceptScheme missing required field: '{field}'")

    concepts = data.get("concepts", {})
    if not isinstance(concepts, dict):
        errors.append("'concepts' must be an object")
        return errors

    required_concept_fields = [
        "prefLabel", "definition", "depth", "broader", "narrower", "related", "sourceRefs"
    ]
    for slug, concept in concepts.items():
        for field in required_concept_fields:
            if field not in concept:
                errors.append(f"Concept '{slug}' missing required field: '{field}'")

    return errors


def validate_references(concepts: dict) -> list[str]:
    """Check all slug references point to existing concepts."""
    errors = []
    slugs = set(concepts.keys())

    for slug, concept in concepts.items():
        for ref in concept.get("broader", []):
            if ref not in slugs:
                errors.append(f"'{slug}' references non-existent broader: '{ref}'")
        for ref in concept.get("narrower", []):
            if ref not in slugs:
                errors.append(f"'{slug}' references non-existent narrower: '{ref}'")
        for ref in concept.get("related", []):
            if ref not in slugs:
                errors.append(f"'{slug}' references non-existent related: '{ref}'")

    return errors


def validate_bidirectional(concepts: dict) -> list[str]:
    """Check broader↔narrower and related↔related symmetry."""
    errors = []

    for slug, concept in concepts.items():
        # If A lists B as broader, B must list A as narrower
        for broader_slug in concept.get("broader", []):
            if broader_slug in concepts:
                parent_narrower = concepts[broader_slug].get("narrower", [])
                if slug not in parent_narrower:
                    errors.append(
                        f"'{slug}' lists '{broader_slug}' as broader, "
                        f"but '{broader_slug}' does not list '{slug}' as narrower"
                    )

        # If A lists B as narrower, B must list A as broader
        for narrower_slug in concept.get("narrower", []):
            if narrower_slug in concepts:
                child_broader = concepts[narrower_slug].get("broader", [])
                if slug not in child_broader:
                    errors.append(
                        f"'{slug}' lists '{narrower_slug}' as narrower, "
                        f"but '{narrower_slug}' does not list '{slug}' as broader"
                    )

        # Related must be symmetric
        for related_slug in concept.get("related", []):
            if related_slug in concepts:
                other_related = concepts[related_slug].get("related", [])
                if slug not in other_related:
                    errors.append(
                        f"'{slug}' lists '{related_slug}' as related, "
                        f"but '{related_slug}' does not list '{slug}' as related"
                    )

    return errors


def validate_no_cycles(concepts: dict) -> list[str]:
    """Detect cycles in broader chains using DFS."""
    errors = []
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {slug: WHITE for slug in concepts}

    def dfs(slug: str, path: list[str]) -> bool:
        color[slug] = GRAY
        path.append(slug)
        for broader_slug in concepts[slug].get("broader", []):
            if broader_slug not in concepts:
                continue
            if color[broader_slug] == GRAY:
                cycle_start = path.index(broader_slug)
                cycle = path[cycle_start:] + [broader_slug]
                errors.append(f"Cycle detected in broader chain: {' → '.join(cycle)}")
                return True
            if color[broader_slug] == WHITE:
                if dfs(broader_slug, path):
                    return True
        path.pop()
        color[slug] = BLACK
        return False

    for slug in concepts:
        if color[slug] == WHITE:
            dfs(slug, [])

    return errors


def validate_orphans(concepts: dict, top_concepts: list[str]) -> list[str]:
    """Every non-top concept must have at least one broader."""
    errors = []
    top_set = set(top_concepts)

    for slug, concept in concepts.items():
        if slug not in top_set and not concept.get("broader"):
            errors.append(f"Orphan concept '{slug}': not a top concept and has no broader")

    return errors


def validate_top_concepts(concepts: dict, top_concepts: list[str]) -> list[str]:
    """topConcepts must match concepts with depth=0 and empty broader."""
    errors = []
    top_set = set(top_concepts)

    # Check declared topConcepts exist and are depth 0
    for slug in top_concepts:
        if slug not in concepts:
            errors.append(f"topConcept '{slug}' not found in concepts")
            continue
        if concepts[slug].get("depth") != 0:
            errors.append(f"topConcept '{slug}' has depth {concepts[slug].get('depth')}, expected 0")
        if concepts[slug].get("broader"):
            errors.append(f"topConcept '{slug}' has broader links (should be empty)")

    # Check all depth-0 concepts with no broader are in topConcepts
    for slug, concept in concepts.items():
        if concept.get("depth") == 0 and not concept.get("broader") and slug not in top_set:
            errors.append(f"Concept '{slug}' has depth=0 and no broader, but is not in topConcepts")

    return errors


def validate_depth_consistency(concepts: dict) -> list[str]:
    """Check depth values are consistent with hierarchy."""
    errors = []

    for slug, concept in concepts.items():
        depth = concept.get("depth")
        if depth is None:
            continue

        # Top concepts should be depth 0
        if not concept.get("broader") and depth != 0:
            errors.append(f"'{slug}' has no broader but depth={depth} (expected 0)")

        # Children should have depth > parent
        for broader_slug in concept.get("broader", []):
            if broader_slug in concepts:
                parent_depth = concepts[broader_slug].get("depth")
                if parent_depth is not None and depth <= parent_depth:
                    errors.append(
                        f"'{slug}' (depth={depth}) is not deeper than "
                        f"broader '{broader_slug}' (depth={parent_depth})"
                    )

    return errors


def validate_no_broader_and_related(concepts: dict) -> list[str]:
    """A concept pair must not be linked by both broader/narrower AND related."""
    errors = []

    for slug, concept in concepts.items():
        hierarchical = set(concept.get("broader", []) + concept.get("narrower", []))
        associative = set(concept.get("related", []))
        overlap = hierarchical & associative
        if overlap:
            for other in sorted(overlap):
                errors.append(
                    f"'{slug}' and '{other}' linked by both hierarchical and related"
                )

    return errors


def validate_concept_count(data: dict) -> list[str]:
    """conceptScheme.conceptCount must match actual concept count."""
    errors = []
    declared = data.get("conceptScheme", {}).get("conceptCount")
    actual = len(data.get("concepts", {}))
    if declared is not None and declared != actual:
        errors.append(f"conceptCount is {declared} but found {actual} concepts")
    return errors


def check_depth_balance(concepts: dict) -> list[str]:
    """Warn if depth distribution is heavily skewed."""
    warnings = []
    depth_counts = defaultdict(int)

    for concept in concepts.values():
        depth_counts[concept.get("depth", -1)] += 1

    total = len(concepts)
    if total == 0:
        return warnings

    for depth in [0, 1, 2]:
        count = depth_counts.get(depth, 0)
        pct = (count / total) * 100
        if pct > 70:
            warnings.append(
                f"Depth {depth} has {count}/{total} concepts ({pct:.0f}%%) — taxonomy may be too flat or deep"
            )

    if depth_counts.get(0, 0) == 0:
        warnings.append("No depth-0 concepts found")
    if depth_counts.get(2, 0) == 0 and total > 5:
        warnings.append("No depth-2 (leaf) concepts — consider adding more specific concepts")

    return warnings


def main():
    parser = argparse.ArgumentParser(description="Gate 2: Validate taxonomy")
    parser.add_argument("taxonomy", help="Path to taxonomy.json")
    args = parser.parse_args()

    print("=" * 60)
    print("GATE 2: Taxonomy Validation")
    print("=" * 60)

    try:
        data = load_json(args.taxonomy)
    except (json.JSONDecodeError, FileNotFoundError) as e:
        print(f"\nFAIL: Cannot load taxonomy: {e}")
        sys.exit(1)

    try:
        schema = load_json(str(SCHEMA_PATH))
    except (json.JSONDecodeError, FileNotFoundError):
        schema = {"required": ["conceptScheme", "concepts", "topConcepts"]}

    errors = []
    warnings = []

    # Schema
    errors.extend(validate_schema(data, schema))
    if errors:
        # Can't continue with deeper checks if structure is wrong
        for e in errors:
            print(f"  ✗ {e}")
        print(f"\n{'=' * 60}")
        print("GATE 2: FAIL")
        print(f"{'=' * 60}")
        sys.exit(1)

    concepts = data.get("concepts", {})
    top_concepts = data.get("topConcepts", [])
    scheme = data.get("conceptScheme", {})

    # All checks
    errors.extend(validate_references(concepts))
    errors.extend(validate_bidirectional(concepts))
    errors.extend(validate_no_cycles(concepts))
    errors.extend(validate_orphans(concepts, top_concepts))
    errors.extend(validate_top_concepts(concepts, top_concepts))
    errors.extend(validate_depth_consistency(concepts))
    errors.extend(validate_no_broader_and_related(concepts))
    errors.extend(validate_concept_count(data))

    warnings.extend(check_depth_balance(concepts))

    # Report
    print(f"\nScheme: {scheme.get('title', '(unknown)')}")
    print(f"Concepts: {len(concepts)}")
    print(f"Top concepts: {len(top_concepts)}")

    depth_counts = defaultdict(int)
    for c in concepts.values():
        depth_counts[c.get("depth", -1)] += 1
    print(f"Depth distribution: {dict(sorted(depth_counts.items()))}")

    if warnings:
        print(f"\nWARNINGS ({len(warnings)}):")
        for w in warnings:
            print(f"  ⚠ {w}")

    if errors:
        print(f"\nERRORS ({len(errors)}):")
        for e in errors:
            print(f"  ✗ {e}")
        print(f"\n{'=' * 60}")
        print("GATE 2: FAIL")
        print(f"{'=' * 60}")
        sys.exit(1)
    else:
        print(f"\n{'=' * 60}")
        print("GATE 2: PASS")
        print(f"{'=' * 60}")
        sys.exit(0)


if __name__ == "__main__":
    main()
