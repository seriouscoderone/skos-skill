#!/usr/bin/env python3
"""Generate concept-map.md — a navigable tree view of the taxonomy.

Reads taxonomy.json and renders an indented tree with markdown links
to individual concept files.

Usage:
  python scripts/generate_concept_map.py <taxonomy.json> <output-path>

Example:
  python scripts/generate_concept_map.py output/taxonomy.json output/concept-map.md
"""

import argparse
import json
import sys


def load_json(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_tree_lines(
    slug: str,
    concepts: dict,
    indent: int = 0,
    visited: set | None = None,
) -> list[str]:
    """Recursively build indented tree lines for a concept and its narrower children."""
    if visited is None:
        visited = set()

    if slug in visited:
        return [f"{'  ' * indent}- [{slug}](./concepts/{slug}.md) *(cycle)*"]

    visited.add(slug)
    concept = concepts.get(slug)
    if concept is None:
        return [f"{'  ' * indent}- {slug} *(missing)*"]

    label = concept["prefLabel"]
    line = f"{'  ' * indent}- [{label}](./concepts/{slug}.md)"

    # Add related indicators
    related = concept.get("related", [])
    if related:
        related_labels = []
        for r in related:
            if r in concepts:
                related_labels.append(concepts[r]["prefLabel"])
        if related_labels:
            line += f"  ↔ {', '.join(related_labels)}"

    lines = [line]

    for child_slug in sorted(concept.get("narrower", [])):
        lines.extend(build_tree_lines(child_slug, concepts, indent + 1, visited.copy()))

    return lines


def generate_concept_map(data: dict) -> str:
    """Generate the full concept-map.md content."""
    scheme = data.get("conceptScheme", {})
    concepts = data.get("concepts", {})
    top_concepts = data.get("topConcepts", [])

    lines = [
        f"# {scheme.get('title', 'Concept Map')}",
        "",
        f"> {scheme.get('description', '')}",
        "",
        f"**{len(concepts)} concepts** across 3 depth levels.",
        "",
        "---",
        "",
        "## Taxonomy Tree",
        "",
        "Navigate by clicking concept links. ↔ indicates cross-cutting related concepts.",
        "",
    ]

    for top_slug in sorted(top_concepts):
        lines.extend(build_tree_lines(top_slug, concepts))

    # Find any concepts not reachable from topConcepts
    reachable = set()

    def collect_reachable(slug: str):
        if slug in reachable:
            return
        reachable.add(slug)
        for child in concepts.get(slug, {}).get("narrower", []):
            collect_reachable(child)

    for ts in top_concepts:
        collect_reachable(ts)

    unreachable = set(concepts.keys()) - reachable
    if unreachable:
        lines.extend([
            "",
            "## Uncategorized Concepts",
            "",
            "These concepts are not reachable from any top concept:",
            "",
        ])
        for slug in sorted(unreachable):
            label = concepts[slug].get("prefLabel", slug)
            lines.append(f"- [{label}](./concepts/{slug}.md)")

    # Index
    lines.extend([
        "",
        "---",
        "",
        "## Alphabetical Index",
        "",
    ])
    for slug in sorted(concepts.keys(), key=lambda s: concepts[s].get("prefLabel", s).lower()):
        label = concepts[slug]["prefLabel"]
        depth = concepts[slug].get("depth", "?")
        lines.append(f"- [{label}](./concepts/{slug}.md) (depth {depth})")

    lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Generate concept-map.md from taxonomy")
    parser.add_argument("taxonomy", help="Path to taxonomy.json")
    parser.add_argument("output", help="Output path for concept-map.md")
    args = parser.parse_args()

    try:
        data = load_json(args.taxonomy)
    except (json.JSONDecodeError, FileNotFoundError) as e:
        print(f"Error: Cannot load taxonomy: {e}", file=sys.stderr)
        sys.exit(1)

    content = generate_concept_map(data)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(content)

    concept_count = len(data.get("concepts", {}))
    print(f"Generated concept-map.md with {concept_count} concepts → {args.output}")


if __name__ == "__main__":
    main()
