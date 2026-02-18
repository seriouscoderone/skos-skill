---
name: skos-distillation-skill
description: >
  Distills document corpora into SKOS-organized knowledge skills. Use when the
  user wants to convert a collection of documents into a structured, navigable
  knowledge base organized by concept taxonomy. Produces a standalone knowledge
  skill with ~600-word concept summaries, SKOS semantic relationships, and
  quality-validated taxonomy.
---

# SKOS Distillation Skill

## Overview

This skill converts a corpus of documents into a **pre-synthesized knowledge skill** organized
by SKOS (Simple Knowledge Organization System) semantic relationships. Instead of RAG
(chunking + retrieval), it distills knowledge into canonical concept summaries that Claude can
navigate with minimal context overhead (~2-4K tokens per query vs. 4-16K for RAG).

**What it produces:**
- `taxonomy.json` — flat concept map with SKOS broader/narrower/related links
- `concepts/*.md` — one ~600-word summary per concept with YAML frontmatter
- `concept-map.md` — navigable tree view of the full taxonomy
- `SKILL.md` — the generated knowledge skill that Claude uses to answer questions

**Execution model:** Claude-interactive. This skill guides you through each phase. No external
API dependencies. Python scripts handle validation between phases.

### When to Use This Skill

- User has 3+ documents on a domain they want to make queryable
- User wants structured knowledge navigation, not keyword search
- User needs consistent, deduplicated answers across a document corpus
- User wants a reusable skill they can load in future sessions

### When NOT to Use This Skill

- Single document summarization (just read the doc)
- Documents that change frequently (this produces a static snapshot)
- Fewer than 3 source documents (not enough to build a useful taxonomy)

---

## Prerequisites

1. **Source documents** — a directory of markdown/text files on a single domain
2. **Output directory** — where the generated skill will be written
3. **Python 3.10+** — for running validation scripts (no pip dependencies)

---

## Workflow Decision Tree

Use this to determine where to start based on what already exists:

```
START
  │
  ├─ Have source docs only?
  │    → Phase 1: Concept Extraction
  │
  ├─ Have extraction-log.json?
  │    → Run Gate 1, then Phase 2: Taxonomy Construction
  │
  ├─ Have taxonomy.json?
  │    → Run Gate 2, then Phase 3: Concept Distillation
  │
  └─ Have taxonomy.json + concepts/*.md?
       → Run Gate 3, then Phase 4: Skill Assembly
```

**Resuming a previous session?** Check which artifacts exist:
- `extraction-log.json` → Phase 1 is done
- `taxonomy.json` → Phase 2 is done
- `concepts/` directory with `.md` files → Phase 3 is done (or in progress)

---

## Phase 1: Concept Extraction

**Goal:** Read source documents one at a time and extract raw concept entries into
`extraction-log.json`.

**Context strategy:** Process documents one at a time. Never load all source docs
simultaneously. Accumulate results to disk after each document.

### 1.1 Corpus Inventory

First, inventory the source documents and initialize the extraction log.

1. List all files in the source directory
2. Create `extraction-log.json` with the initial structure:

```json
{
  "schemeTitle": "Working Title for This Domain",
  "sourceDir": "path/to/source/docs",
  "processedDocs": [],
  "entries": []
}
```

3. Confirm the corpus with the user:
   - Number of documents found
   - Ask for a working title for the concept scheme
   - Ask if any documents should be excluded

### 1.2 Document-by-Document Extraction

For **each** source document, one at a time:

1. **Read** the document
2. **Extract** concepts — look for:
   - Named entities, technical terms, domain-specific vocabulary
   - Definitions (explicit or implied)
   - Relationships between terms (hierarchical, associative)
   - Recurring themes that deserve their own concept entry
3. **For each concept found**, create an entry:

```json
{
  "prefLabel": "Preferred Term",
  "altLabels": ["Synonym", "Abbreviation"],
  "definition": "One clear sentence defining this concept.",
  "scopeNote": "What this concept does NOT cover (optional).",
  "sourceRef": "filename.md",
  "relatedTerms": ["Other Term", "Adjacent Concept"]
}
```

4. **Append** entries to `extraction-log.json` and add the filename to `processedDocs`
5. **Write** the updated file to disk before moving to the next document

**Extraction guidelines:**
- Prefer 10-30 concepts per source document (adjust to document density)
- Use the most specific reasonable term as `prefLabel`
- `definition` must be standalone — understandable without reading the source
- `relatedTerms` captures raw associations; hierarchy comes in Phase 2
- If a concept was already extracted from a previous document, add a new entry anyway
  (deduplication happens in Phase 2)

### 1.3 Quality Gate 1

Run the extraction validator:

```bash
python scripts/validate_extraction.py extraction-log.json path/to/source/docs
```

**What it checks:**
- All source documents are listed in `processedDocs`
- Every entry has non-empty `prefLabel`, `definition`, and `sourceRef`
- Minimum concept count met (default: 3)
- Warns on duplicate prefLabels (expected — deduplication is Phase 2)

**If Gate 1 fails:** Read the error messages and fix the extraction log. Common fixes:
- Process any skipped documents
- Add missing definitions
- Ensure sourceRef filenames match actual files

**If Gate 1 passes:** Proceed to Phase 2.

---

## Phase 2: Taxonomy Construction

**Goal:** Merge duplicate concepts, build the SKOS hierarchy, and produce `taxonomy.json`.

**Context strategy:** Work only with `extraction-log.json` (compact). Do not re-read source
documents.

### 2.1 Merge & Deduplicate

1. **Read** `extraction-log.json`
2. **Group** entries with identical or near-identical prefLabels
3. **For each group:**
   - Pick the best `prefLabel` (most precise, commonly used term)
   - Demote alternatives to `altLabels`
   - Merge definitions — keep the most complete one
   - Union `sourceRefs` from all entries
   - Union `relatedTerms`
4. **Generate slugs** — lowercase, hyphenated, URL-safe (e.g., "Machine Learning" → `machine-learning`)
5. **Target:** 15-50 concepts for a typical corpus. If you have more, consider merging
   overly specific concepts. If fewer, check if you missed important themes.

### 2.2 Build Hierarchy

Assign each concept a depth and establish broader/narrower links:

| Depth | Role | Count guidance |
|-------|------|---------------|
| 0 | Top-level domain pillars | 2-5 concepts |
| 1 | Core topics | ~40-60% of total |
| 2 | Specific details, leaf nodes | remaining |

**Rules:**
- Every depth-0 concept has `broader: []` and appears in `topConcepts`
- Every depth-1 concept has exactly one broader (a depth-0 concept)
- Every depth-2 concept has exactly one broader (a depth-1 concept)
- A concept's `narrower` array is the inverse of its children's `broader`
- **No cycles** — a concept cannot be its own ancestor

**Process:**
1. Identify 2-5 top-level themes that span the corpus → depth 0
2. For each remaining concept, assign it under the most relevant top concept → depth 1
3. If a depth-1 concept has sub-topics, split them out as depth-2 leaves
4. Ensure every non-top concept has exactly one broader link
5. Populate `narrower` arrays as the inverse of `broader`

### 2.3 Assign Related Links

Add `related` links for cross-cutting associations:

- Use `relatedTerms` from extraction entries as hints
- A concept pair connected by `related` must NOT also be connected by `broader`/`narrower`
- `related` is symmetric — if A→B then B→A
- Typical: 0-3 related links per concept

### 2.4 Build taxonomy.json

Assemble the final structure:

```json
{
  "conceptScheme": {
    "id": "scheme-slug",
    "title": "Human-Readable Title",
    "description": "What this domain covers.",
    "created": "YYYY-MM-DD",
    "sourceDocCount": 15,
    "conceptCount": 42
  },
  "concepts": {
    "concept-slug": {
      "prefLabel": "Preferred Term",
      "altLabels": ["Synonym"],
      "definition": "One-sentence definition.",
      "scopeNote": "What this concept is NOT.",
      "depth": 0,
      "broader": [],
      "narrower": ["child-slug"],
      "related": ["sibling-slug"],
      "sourceRefs": ["doc1.md"]
    }
  },
  "topConcepts": ["concept-slug-1"]
}
```

Write `taxonomy.json` to the working directory.

### 2.5 Quality Gate 2

Run the taxonomy validator:

```bash
python scripts/validate_taxonomy.py taxonomy.json
```

**What it checks:**
- Schema compliance (all required fields present)
- No references to non-existent concept slugs
- Bidirectional consistency (broader↔narrower, related↔related)
- No cycles in broader chains
- No orphan concepts (every non-top concept has a broader)
- topConcepts match depth-0 concepts with empty broader
- conceptCount matches actual count
- Depth consistency (children deeper than parents)
- No concept pair linked by both hierarchical and related
- Warns on skewed depth distribution

**If Gate 2 fails:** Read the errors and fix taxonomy.json. Common fixes:
- Add missing inverse links (broader↔narrower)
- Make related links symmetric
- Remove cycles by reassigning broader links
- Add orphaned concepts to the hierarchy
- Update topConcepts list

**If Gate 2 passes:** Proceed to Phase 3.

---

## Phase 3: Concept Distillation

**Goal:** Write one markdown file per concept (~600 words each) following the standard template.

**Context strategy:** Write one concept file at a time. For each concept, read only:
- Its entry in `taxonomy.json`
- Relevant entries from `extraction-log.json` (filter by matching prefLabel/altLabels)
- The concept template (below)

### 3.1 Write Concept Files

Create a `concepts/` directory. For each concept in `taxonomy.json`:

1. **Read** the concept's taxonomy entry
2. **Read** matching extraction entries for source material
3. **Write** `concepts/{slug}.md` following this template:

```markdown
---
id: {slug}
prefLabel: "{label}"
altLabels: [{comma-separated quoted labels}]
depth: {N}
broader: [{comma-separated quoted slugs}]
narrower: [{comma-separated quoted slugs}]
related: [{comma-separated quoted slugs}]
---

# {prefLabel}

## Definition

One crisp paragraph defining this concept. Should be standalone-answerable —
a reader with no other context can understand what this concept means.
Aim for 2-4 sentences.

## Key Facts

- 3-7 bullets of non-obvious, high-value facts
- Each fact should add information not obvious from the definition
- Prefer concrete specifics over vague generalities
- Include quantitative data when available from sources

## Rules & Constraints

- Conditions, constraints, or rules that govern this concept
- Include "if X then Y" patterns where applicable
- Omit this section entirely if the concept has no meaningful rules

## Examples

- **Example name**: Brief explanation and why it illustrates this concept
- Include 2-4 concrete examples
- Prefer real-world instances over abstract descriptions

## Disambiguation

> **{This concept}** vs **{Commonly confused concept}**: Key difference.

Include if this concept is commonly confused with related concepts.
Omit this section if there is no meaningful disambiguation needed.

## Navigation

- **Up**: [Parent Label](./parent-slug.md)
- **Down**: [Child Label](./child-slug.md), [Child Label](./child-slug.md)
- **Related**: [Related Label](./related-slug.md)
```

**Writing guidelines:**
- Target **600 words** (acceptable range: 400-800)
- Write for a knowledgeable reader — no need to over-explain basics
- The Definition section should fully answer "what is X?" without other context
- Key Facts should contain information that would surprise a non-specialist
- Navigation links use relative paths (`./slug.md`)
- For top-level concepts (no broader), use `- **Up**: *(top-level concept)*`
- For leaf concepts (no narrower), omit the Down line or use `- **Down**: *(none)*`
- All slugs in frontmatter and navigation must match taxonomy.json exactly

### 3.2 Quality Gate 3

Run the concept files validator:

```bash
python scripts/validate_concepts.py taxonomy.json concepts/
```

**What it checks:**
- Every concept in taxonomy has a corresponding `.md` file
- YAML frontmatter has required fields (id, prefLabel, depth, broader, narrower, related)
- Frontmatter `id` matches the filename slug
- Required sections present (Definition, Key Facts, Navigation)
- Word count within 400-800 range
- Navigation links resolve to actual concept files in the taxonomy

**If Gate 3 fails:** Read the errors and fix concept files. Common fixes:
- Write missing concept files
- Add missing frontmatter fields
- Expand or trim content to hit word count targets
- Fix navigation links to match actual slugs

**If Gate 3 passes:** Proceed to Phase 4.

---

## Phase 4: Skill Assembly

**Goal:** Generate the output knowledge skill — a standalone directory that Claude can use
to answer domain questions.

**Context strategy:** Work from `taxonomy.json` and templates only.

### 4.1 Prepare Output Directory

Create the output directory structure:

```
{output-dir}/
├── SKILL.md          ← generated knowledge skill
├── taxonomy.json     ← copy from working dir
├── concept-map.md    ← generated tree view
└── concepts/         ← copy from working dir
    ├── concept-a.md
    ├── concept-b.md
    └── ...
```

### 4.2 Generate concept-map.md

Run the concept map generator:

```bash
python scripts/generate_concept_map.py taxonomy.json {output-dir}/concept-map.md
```

This produces a navigable tree view with:
- Indented hierarchy following broader/narrower links
- Markdown links to each concept file
- Cross-cutting related concept indicators (↔)
- Alphabetical index of all concepts

### 4.3 Generate Output SKILL.md

Generate the output skill's SKILL.md using the template at
`references/output-skill-template.md`. Fill in all placeholders:

| Placeholder | Source |
|-------------|--------|
| `{scheme-id}` | `conceptScheme.id` from taxonomy.json |
| `{scheme-title}` | `conceptScheme.title` |
| `{scheme-description-short}` | First sentence of `conceptScheme.description` |
| `{concept-count}` | `conceptScheme.conceptCount` |
| `{top-concepts-list}` | Bulleted list of top concepts with links |
| `{depth-N-count}` | Count of concepts at each depth level |
| `{concept-listing}` | Bulleted list: `- [{prefLabel}](concepts/{slug}.md)` |
| `{source-doc-count}` | `conceptScheme.sourceDocCount` |
| `{created-date}` | `conceptScheme.created` |

### 4.4 Copy Files to Output

1. Copy `taxonomy.json` to `{output-dir}/taxonomy.json`
2. Copy `concepts/` directory to `{output-dir}/concepts/`

### 4.5 Final Summary

Report to the user:
- Output directory path
- Total concepts generated
- Depth distribution (how many at each level)
- Top concepts list
- How to use the generated skill: load `{output-dir}/SKILL.md` in a new Claude session

---

## Reference Files

This skill includes the following reference materials:

| File | Purpose |
|------|---------|
| `references/extraction-schema.json` | JSON Schema for extraction-log.json |
| `references/taxonomy-schema.json` | JSON Schema for taxonomy.json |
| `references/concept-template.md` | Template for individual concept files |
| `references/output-skill-template.md` | Template for the generated skill's SKILL.md |
| `references/skos-reference.md` | SKOS vocabulary quick reference |
| `references/serialization-formats.md` | SKOS serialization formats (Turtle, JSON-LD, etc.) |

### Validation Scripts

| Script | Gate | Purpose |
|--------|------|---------|
| `scripts/validate_extraction.py` | Gate 1 | Validates extraction-log.json |
| `scripts/validate_taxonomy.py` | Gate 2 | Validates taxonomy.json |
| `scripts/validate_concepts.py` | Gate 3 | Validates concept files |
| `scripts/generate_concept_map.py` | Utility | Generates concept-map.md |

---

## Example Usage Patterns

### Pattern 1: Full Pipeline

```
User: I have a folder of research papers on climate science at ./papers/.
      Convert them into a knowledge skill.

Claude: [Inventories ./papers/, finds 12 documents]
        [Phase 1: Extracts concepts document by document → extraction-log.json]
        [Gate 1: PASS — 12 docs processed, 87 raw entries]
        [Phase 2: Merges to 34 concepts, builds 3-level taxonomy → taxonomy.json]
        [Gate 2: PASS — no cycles, all links bidirectional]
        [Phase 3: Writes 34 concept files → concepts/*.md]
        [Gate 3: PASS — all files valid, word counts in range]
        [Phase 4: Assembles output skill → ./climate-science-knowledge/]

Output: ./climate-science-knowledge/
        ├── SKILL.md (load this in a new session)
        ├── taxonomy.json
        ├── concept-map.md
        └── concepts/ (34 files)
```

### Pattern 2: Resume from Phase 2

```
User: I already extracted concepts. Here's my extraction-log.json.
      Continue from Phase 2.

Claude: [Reads extraction-log.json]
        [Gate 1: PASS]
        [Phase 2: Builds taxonomy → taxonomy.json]
        [Continues through Phases 3-4...]
```

### Pattern 3: Fix and Re-validate

```
User: Gate 2 failed with cycle errors. I fixed taxonomy.json. Re-run validation.

Claude: [Runs Gate 2 again]
        [Gate 2: PASS]
        [Continues to Phase 3...]
```

### Pattern 4: Partial Phase 3

```
User: I wrote 20 of 34 concept files and ran out of context. Continue Phase 3.

Claude: [Reads taxonomy.json, checks concepts/ directory]
        [Identifies 14 remaining concepts]
        [Writes remaining concept files one at a time]
        [Runs Gate 3...]
```

---

## Architecture Notes

### Context Window Strategy

Each phase is designed to operate within Claude's context window:

| Phase | What's loaded | Typical size |
|-------|--------------|-------------|
| 1 | One source doc + extraction-log.json | 5-15K tokens |
| 2 | extraction-log.json only | 3-8K tokens |
| 3 | taxonomy.json + 1 concept's extraction entries | 3-6K tokens |
| 4 | taxonomy.json + templates | 4-8K tokens |

### Interruption & Resume

Every phase writes state to disk after each atomic unit of work:
- Phase 1: after each document
- Phase 2: taxonomy.json is written once (atomic)
- Phase 3: after each concept file
- Phase 4: after each output file

To resume: check which artifacts exist (see Workflow Decision Tree) and pick up from there.

### SKOS Alignment

This skill uses a subset of SKOS properties:

| SKOS Property | Used As |
|---------------|---------|
| `skos:ConceptScheme` | `conceptScheme` in taxonomy.json |
| `skos:Concept` | Each entry in `concepts` map |
| `skos:prefLabel` | `prefLabel` — one preferred term |
| `skos:altLabel` | `altLabels` — synonyms/abbreviations |
| `skos:definition` | `definition` — one-sentence meaning |
| `skos:scopeNote` | `scopeNote` — boundaries/exclusions |
| `skos:broader` | `broader` — parent concepts |
| `skos:narrower` | `narrower` — child concepts |
| `skos:related` | `related` — cross-cutting associations |
| `skos:hasTopConcept` | `topConcepts` array |

For the full SKOS vocabulary, see `references/skos-reference.md`.
