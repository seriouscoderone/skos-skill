# SKOS Quick Reference

Namespace: `http://www.w3.org/2004/02/skos/core#`
Prefix: `skos:`
Specification: SKOS Reference (W3C Recommendation, 18 August 2009)

Common prefixes used alongside SKOS:

```turtle
@prefix skos:  <http://www.w3.org/2004/02/skos/core#> .
@prefix rdf:   <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs:  <http://www.w3.org/2000/01/rdf-schema#> .
@prefix dct:   <http://purl.org/dc/terms/> .
@prefix xsd:   <http://www.w3.org/2001/XMLSchema#> .
```

---

## 1. Core Classes

| Class | URI | Description |
|---|---|---|
| ConceptScheme | `skos:ConceptScheme` | An aggregation of concepts (a vocabulary/thesaurus). |
| Concept | `skos:Concept` | A unit of thought; the primary entity in SKOS. |
| Collection | `skos:Collection` | An unordered group of concepts (not a concept itself). |
| OrderedCollection | `skos:OrderedCollection` | A group of concepts with a meaningful sequence. Subclass of Collection. |

```turtle
ex:myScheme a skos:ConceptScheme ;
    dct:title "Example Vocabulary"@en ;
    skos:hasTopConcept ex:topConcept .

ex:animals a skos:Concept ;
    skos:inScheme ex:myScheme ;
    skos:prefLabel "Animals"@en .

ex:taxonomicRanks a skos:Collection ;
    skos:prefLabel "Taxonomic Ranks"@en ;
    skos:member ex:kingdom, ex:phylum, ex:class .

ex:sizeOrder a skos:OrderedCollection ;
    skos:prefLabel "Sizes"@en ;
    skos:memberList ( ex:small ex:medium ex:large ) .
```

---

## 2. Labeling Properties

All labeling properties take `rdf:langString` (language-tagged literal) values.

| Property | URI | Notes |
|---|---|---|
| prefLabel | `skos:prefLabel` | Preferred lexical label. **At most one per language tag** per resource. |
| altLabel | `skos:altLabel` | Alternative label (synonyms, abbreviations, acronyms). Multiple allowed per language. |
| hiddenLabel | `skos:hiddenLabel` | For search/indexing only; not displayed. Covers misspellings, deprecated terms. |

**Critical rule:** `prefLabel`, `altLabel`, and `hiddenLabel` are pairwise disjoint. A single resource MUST NOT have the same literal as both prefLabel and altLabel (or any other combination).

```turtle
ex:cars a skos:Concept ;
    skos:prefLabel "Cars"@en ;
    skos:prefLabel "Voitures"@fr ;
    skos:altLabel "Automobiles"@en ;
    skos:altLabel "Motor vehicles"@en ;
    skos:hiddenLabel "Carz"@en .   # common misspelling
```

---

## 3. Semantic Relations

### Hierarchical Relations

| Property | URI | Inverse | Transitive? |
|---|---|---|---|
| broader | `skos:broader` | `skos:narrower` | No (asserted links only) |
| narrower | `skos:narrower` | `skos:broader` | No |
| broaderTransitive | `skos:broaderTransitive` | `skos:narrowerTransitive` | Yes |
| narrowerTransitive | `skos:narrowerTransitive` | `skos:broaderTransitive` | Yes |

- `broader` and `narrower` are used for **direct** (asserted) parent-child links.
- `broaderTransitive` and `narrowerTransitive` are the transitive closures. They are **not intended for direct assertion**; they exist so reasoners can infer indirect ancestry.
- `broader` is a subproperty of `broaderTransitive`.

```turtle
ex:poodle skos:broader ex:dog .
ex:dog skos:broader ex:mammal .
# A reasoner infers: ex:poodle skos:broaderTransitive ex:mammal .
```

### Associative Relations

| Property | URI | Symmetric? |
|---|---|---|
| related | `skos:related` | Yes |

- `related` links concepts that are associated but not hierarchically related.
- A concept pair MUST NOT have both `broader`/`narrower` AND `related` between them (disjointness constraint).

```turtle
ex:birds skos:related ex:ornithology .
```

---

## 4. Mapping Properties

Used for links **between different ConceptSchemes**. All mapping properties are subproperties of `skos:semanticRelation` or `skos:mappingRelation`.

| Property | URI | Semantics | Transitive? | Symmetric? |
|---|---|---|---|---|
| exactMatch | `skos:exactMatch` | Equivalent meaning; interchangeable | Yes | Yes |
| closeMatch | `skos:closeMatch` | Sufficiently similar for some uses | No | Yes |
| broadMatch | `skos:broadMatch` | Target has broader meaning | No | No |
| narrowMatch | `skos:narrowMatch` | Target has narrower meaning | No | No |
| relatedMatch | `skos:relatedMatch` | Associative cross-scheme link | No | Yes |

- `exactMatch` is transitive: if A exactMatch B and B exactMatch C, then A exactMatch C.
- `broadMatch` is a subproperty of `broader`; `narrowMatch` of `narrower`; `relatedMatch` of `related`.
- Mapping properties should link concepts in **different** schemes.

```turtle
ex:h2o skos:exactMatch dbpedia:Water .
ex:vehicle skos:broadMatch loc:TransportationEquipment .
ex:jazz skos:closeMatch musicont:JazzMusic .
ex:painting skos:relatedMatch getty:VisualArts .
```

---

## 5. Documentation Properties

All take literal values (plain or language-tagged).

| Property | URI | Purpose |
|---|---|---|
| definition | `skos:definition` | Formal statement of meaning. |
| scopeNote | `skos:scopeNote` | Guidance on intended use/scope of the concept. |
| historyNote | `skos:historyNote` | Past state or origin of the concept. |
| editorialNote | `skos:editorialNote` | Internal maintenance notes (not for end users). |
| changeNote | `skos:changeNote` | Record of modifications. |
| example | `skos:example` | Example of the concept's use. |
| notation | `skos:notation` | A code or identifier (typed literal, not language-tagged). |

```turtle
ex:ml a skos:Concept ;
    skos:prefLabel "Machine Learning"@en ;
    skos:definition "A subset of AI focused on algorithms that learn from data."@en ;
    skos:scopeNote "Use for supervised, unsupervised, and reinforcement learning."@en ;
    skos:example "Classification of images using neural networks."@en ;
    skos:notation "004.8"^^ex:deweyDecimal ;
    skos:editorialNote "Review scope after 2025 taxonomy update."@en .
```

**Note on `notation`:** Unlike labels, notations are typed literals (not language-tagged). They often carry a datatype URI indicating the coding system (e.g., DDC, UDC).

---

## 6. Structural Properties

| Property | URI | Domain | Range | Notes |
|---|---|---|---|---|
| inScheme | `skos:inScheme` | Resource | ConceptScheme | Asserts membership in a scheme. |
| hasTopConcept | `skos:hasTopConcept` | ConceptScheme | Concept | Top-level concept with no broader in this scheme. |
| topConceptOf | `skos:topConceptOf` | Concept | ConceptScheme | Inverse of hasTopConcept. |
| member | `skos:member` | Collection | Concept or Collection | Unordered membership. |
| memberList | `skos:memberList` | OrderedCollection | rdf:List | Ordered membership (RDF list of concepts). |

- Every `Concept` SHOULD have at least one `inScheme` assertion.
- `topConceptOf` is the inverse of `hasTopConcept`. Asserting one implies the other.
- `memberList` uses an RDF list (`rdf:first`/`rdf:rest` chain) to preserve order.

```turtle
ex:myScheme a skos:ConceptScheme ;
    skos:hasTopConcept ex:science, ex:arts .

ex:physics a skos:Concept ;
    skos:inScheme ex:myScheme ;
    skos:broader ex:science ;
    skos:topConceptOf ex:myScheme .  # only if physics is a top concept
```

---

## 7. Integrity Constraints

These are not enforced by SKOS itself (OWL cannot express all of them) but conforming data SHOULD satisfy them.

### 7.1 Hierarchical Cycle-Free

The `broader`/`narrower` transitive closure MUST be cycle-free.
A concept cannot be broader than itself, directly or transitively.

```
# INVALID: cycle
ex:a skos:broader ex:b .
ex:b skos:broader ex:a .
```

### 7.2 Disjointness of Hierarchical and Associative

A pair of concepts MUST NOT be related by both `skos:related` and `skos:broaderTransitive` (in either direction).

```
# INVALID: ex:a and ex:b linked by both broader and related
ex:a skos:broader ex:b .
ex:a skos:related ex:b .
```

### 7.3 Label Uniqueness

No two concepts in the **same ConceptScheme** SHOULD have the same `prefLabel` in the same language (S14 condition).

### 7.4 Label Disjointness

For any single resource, the sets of values for `prefLabel`, `altLabel`, and `hiddenLabel` MUST be pairwise disjoint.

### 7.5 Unique prefLabel per Language

A resource MUST NOT have more than one `prefLabel` per language tag.

```
# INVALID: two English prefLabels
ex:x skos:prefLabel "Foo"@en ;
     skos:prefLabel "Bar"@en .
```

### 7.6 Mapping Property Usage

Mapping properties (`exactMatch`, `closeMatch`, `broadMatch`, `narrowMatch`, `relatedMatch`) SHOULD link concepts in **different** ConceptSchemes.

### 7.7 exactMatch / broadMatch Disjointness

A pair of concepts SHOULD NOT be linked by both `exactMatch` and `broadMatch` (or `narrowMatch`).

### 7.8 Collections Are Not Concepts

`skos:Collection` and `skos:Concept` are disjoint classes. A resource cannot be both.

---

## 8. Minimal Valid Vocabulary Template

```turtle
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix dct:  <http://purl.org/dc/terms/> .
@prefix ex:   <http://example.org/> .

ex:scheme a skos:ConceptScheme ;
    dct:title "My Vocabulary"@en ;
    skos:hasTopConcept ex:root .

ex:root a skos:Concept ;
    skos:inScheme ex:scheme ;
    skos:topConceptOf ex:scheme ;
    skos:prefLabel "Root Concept"@en .

ex:child a skos:Concept ;
    skos:inScheme ex:scheme ;
    skos:prefLabel "Child Concept"@en ;
    skos:broader ex:root .
```

---

## 9. SKOS-XL (Extended Labels)

SKOS-XL reifies labels as resources, enabling metadata on labels themselves. Namespace: `http://www.w3.org/2008/05/skos-xl#`

| Property | Replaces | Notes |
|---|---|---|
| `skosxl:prefLabel` | `skos:prefLabel` | Range is `skosxl:Label` (a resource, not a literal). |
| `skosxl:altLabel` | `skos:altLabel` | Same pattern. |
| `skosxl:hiddenLabel` | `skos:hiddenLabel` | Same pattern. |
| `skosxl:literalForm` | -- | The actual string value of a Label resource. Exactly one per Label. |

```turtle
@prefix skosxl: <http://www.w3.org/2008/05/skos-xl#> .

ex:concept1 skosxl:prefLabel ex:label1 .

ex:label1 a skosxl:Label ;
    skosxl:literalForm "Artificial Intelligence"@en ;
    dct:created "2024-01-15"^^xsd:date .
```

Use SKOS-XL when you need to: track label provenance, record creation/modification dates on labels, link labels across resources, or attach any metadata to the label itself.

---

## 10. Common Serialization Notes

- **Turtle** (.ttl): Most human-readable; preferred for authoring and review.
- **RDF/XML** (.rdf): Legacy; some tools still require it.
- **JSON-LD** (.jsonld): Best for web APIs and JavaScript tooling.
- **N-Triples** (.nt): Line-based; useful for streaming and bulk processing.

All are semantically equivalent RDF serializations. Choose based on tooling needs.
