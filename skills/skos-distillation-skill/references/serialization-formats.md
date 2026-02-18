# SKOS Serialization Formats Reference

## Standard Namespace Prefixes

| Prefix   | URI                                              |
|----------|--------------------------------------------------|
| skos:    | http://www.w3.org/2004/02/skos/core#             |
| dcterms: | http://purl.org/dc/terms/                        |
| rdf:     | http://www.w3.org/1999/02/22-rdf-syntax-ns#      |
| rdfs:    | http://www.w3.org/2000/01/rdf-schema#            |
| owl:     | http://www.w3.org/2002/07/owl#                   |
| xsd:     | http://www.w3.org/2001/XMLSchema#                |

---

## 1. Turtle (.ttl) — Primary Format

Turtle is the most widely used format for SKOS vocabularies. It is compact, human-readable, and well-supported by RDF tooling.

**File extension:** `.ttl`
**MIME type:** `text/turtle`

### Complete Example

```turtle
@prefix skos:    <http://www.w3.org/2004/02/skos/core#> .
@prefix dcterms: <http://purl.org/dc/terms/> .
@prefix rdf:     <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs:    <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl:     <http://www.w3.org/2002/07/owl#> .
@prefix xsd:     <http://www.w3.org/2001/XMLSchema#> .
@prefix ex:      <http://example.org/vehicles/> .

ex:vehicleTypes a skos:ConceptScheme ;
    dcterms:title "Vehicle Types"@en ;
    dcterms:creator "Example Organization" ;
    dcterms:created "2025-01-15"^^xsd:date ;
    skos:hasTopConcept ex:landVehicle, ex:watercraft .

ex:landVehicle a skos:Concept ;
    skos:inScheme ex:vehicleTypes ;
    skos:topConceptOf ex:vehicleTypes ;
    skos:prefLabel "Land vehicle"@en ;
    skos:altLabel "Ground vehicle"@en ;
    skos:definition "A vehicle that travels on land."@en ;
    skos:narrower ex:automobile, ex:bicycle .

ex:automobile a skos:Concept ;
    skos:inScheme ex:vehicleTypes ;
    skos:prefLabel "Automobile"@en ;
    skos:altLabel "Car"@en, "Motor car"@en ;
    skos:broader ex:landVehicle ;
    skos:notation "AUTO" ;
    skos:example "Sedan, SUV, Hatchback"@en .

ex:bicycle a skos:Concept ;
    skos:inScheme ex:vehicleTypes ;
    skos:prefLabel "Bicycle"@en ;
    skos:broader ex:landVehicle ;
    skos:related ex:watercraft ;
    skos:scopeNote "Includes human-powered and electric-assist bicycles."@en .

ex:watercraft a skos:Concept ;
    skos:inScheme ex:vehicleTypes ;
    skos:topConceptOf ex:vehicleTypes ;
    skos:prefLabel "Watercraft"@en ;
    skos:altLabel "Boat"@en ;
    skos:definition "A vehicle designed for travel on water."@en ;
    skos:related ex:bicycle .
```

### Turtle Syntax Notes

- Statements end with `.` (period). Use `;` to continue same subject, `,` to continue same predicate.
- Language tags: `"label"@en`. Typed literals: `"2025-01-15"^^xsd:date`. `a` = `rdf:type`.

---

## 2. JSON-LD (.jsonld) — Web-Friendly Format

JSON-LD is ideal for web APIs and JavaScript-based applications. It embeds linked data semantics in standard JSON.

**File extension:** `.jsonld`  |  **MIME type:** `application/ld+json`

### Complete Example

```json
{
  "@context": {
    "skos": "http://www.w3.org/2004/02/skos/core#",
    "dcterms": "http://purl.org/dc/terms/",
    "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
    "owl": "http://www.w3.org/2002/07/owl#",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
    "ex": "http://example.org/vehicles/"
  },
  "@graph": [
    {
      "@id": "ex:vehicleTypes",
      "@type": "skos:ConceptScheme",
      "dcterms:title": { "@value": "Vehicle Types", "@language": "en" },
      "dcterms:creator": "Example Organization",
      "dcterms:created": { "@value": "2025-01-15", "@type": "xsd:date" },
      "skos:hasTopConcept": [
        { "@id": "ex:landVehicle" },
        { "@id": "ex:watercraft" }
      ]
    },
    {
      "@id": "ex:landVehicle",
      "@type": "skos:Concept",
      "skos:inScheme": { "@id": "ex:vehicleTypes" },
      "skos:topConceptOf": { "@id": "ex:vehicleTypes" },
      "skos:prefLabel": { "@value": "Land vehicle", "@language": "en" },
      "skos:altLabel": { "@value": "Ground vehicle", "@language": "en" },
      "skos:definition": { "@value": "A vehicle that travels on land.", "@language": "en" },
      "skos:narrower": [
        { "@id": "ex:automobile" },
        { "@id": "ex:bicycle" }
      ]
    },
    {
      "@id": "ex:automobile",
      "@type": "skos:Concept",
      "skos:inScheme": { "@id": "ex:vehicleTypes" },
      "skos:prefLabel": { "@value": "Automobile", "@language": "en" },
      "skos:altLabel": [
        { "@value": "Car", "@language": "en" },
        { "@value": "Motor car", "@language": "en" }
      ],
      "skos:broader": { "@id": "ex:landVehicle" },
      "skos:notation": "AUTO",
      "skos:example": { "@value": "Sedan, SUV, Hatchback", "@language": "en" }
    },
    {
      "@id": "ex:bicycle",
      "@type": "skos:Concept",
      "skos:inScheme": { "@id": "ex:vehicleTypes" },
      "skos:prefLabel": { "@value": "Bicycle", "@language": "en" },
      "skos:broader": { "@id": "ex:landVehicle" },
      "skos:related": { "@id": "ex:watercraft" },
      "skos:scopeNote": { "@value": "Includes human-powered and electric-assist bicycles.", "@language": "en" }
    },
    {
      "@id": "ex:watercraft",
      "@type": "skos:Concept",
      "skos:inScheme": { "@id": "ex:vehicleTypes" },
      "skos:topConceptOf": { "@id": "ex:vehicleTypes" },
      "skos:prefLabel": { "@value": "Watercraft", "@language": "en" },
      "skos:altLabel": { "@value": "Boat", "@language": "en" },
      "skos:definition": { "@value": "A vehicle designed for travel on water.", "@language": "en" },
      "skos:related": { "@id": "ex:bicycle" }
    }
  ]
}
```

### JSON-LD Notes

- Use `@graph` to hold multiple resources in a single document.
- Language-tagged strings require the `{ "@value": ..., "@language": ... }` form.
- References to other resources use `{ "@id": "..." }`.
- Multiple values for the same property use a JSON array.

---

## 3. RDF/XML (.rdf)

RDF/XML is the original W3C serialization. Verbose but important for legacy systems and enterprise tooling.

**File extension:** `.rdf`  |  **MIME type:** `application/rdf+xml`

### Complete Example

```xml
<?xml version="1.0" encoding="UTF-8"?>
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"
    xmlns:skos="http://www.w3.org/2004/02/skos/core#"
    xmlns:dcterms="http://purl.org/dc/terms/"
    xmlns:xsd="http://www.w3.org/2001/XMLSchema#"
    xml:base="http://example.org/vehicles/">
  <skos:ConceptScheme rdf:about="vehicleTypes">
    <dcterms:title xml:lang="en">Vehicle Types</dcterms:title>
    <dcterms:creator>Example Organization</dcterms:creator>
    <dcterms:created rdf:datatype="http://www.w3.org/2001/XMLSchema#date">2025-01-15</dcterms:created>
    <skos:hasTopConcept rdf:resource="landVehicle"/>
    <skos:hasTopConcept rdf:resource="watercraft"/>
  </skos:ConceptScheme>
  <skos:Concept rdf:about="landVehicle">
    <skos:inScheme rdf:resource="vehicleTypes"/>
    <skos:topConceptOf rdf:resource="vehicleTypes"/>
    <skos:prefLabel xml:lang="en">Land vehicle</skos:prefLabel>
    <skos:altLabel xml:lang="en">Ground vehicle</skos:altLabel>
    <skos:narrower rdf:resource="automobile"/>
    <skos:narrower rdf:resource="bicycle"/>
  </skos:Concept>
  <skos:Concept rdf:about="automobile">
    <skos:inScheme rdf:resource="vehicleTypes"/>
    <skos:prefLabel xml:lang="en">Automobile</skos:prefLabel>
    <skos:altLabel xml:lang="en">Car</skos:altLabel>
    <skos:broader rdf:resource="landVehicle"/>
    <skos:notation>AUTO</skos:notation>
  </skos:Concept>
  <skos:Concept rdf:about="bicycle">
    <skos:inScheme rdf:resource="vehicleTypes"/>
    <skos:prefLabel xml:lang="en">Bicycle</skos:prefLabel>
    <skos:broader rdf:resource="landVehicle"/>
    <skos:related rdf:resource="watercraft"/>
  </skos:Concept>
  <skos:Concept rdf:about="watercraft">
    <skos:inScheme rdf:resource="vehicleTypes"/>
    <skos:topConceptOf rdf:resource="vehicleTypes"/>
    <skos:prefLabel xml:lang="en">Watercraft</skos:prefLabel>
    <skos:altLabel xml:lang="en">Boat</skos:altLabel>
    <skos:related rdf:resource="bicycle"/>
  </skos:Concept>
</rdf:RDF>
```

Key differences from Turtle: language tags use `xml:lang`, references use `rdf:resource`, typed literals use `rdf:datatype`, and `xml:base` resolves relative URIs.

---

## 4. N-Triples (.nt)

Line-based format: each line is `<subject> <predicate> <object> .` with full URIs (no prefixes).

**File extension:** `.nt`  |  **MIME type:** `application/n-triples`

**When to use:** streaming large datasets, append-only triple logging, diff-friendly version control, or tools requiring the simplest RDF syntax.

```
<http://example.org/vehicles/vehicleTypes> <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <http://www.w3.org/2004/02/skos/core#ConceptScheme> .
<http://example.org/vehicles/vehicleTypes> <http://purl.org/dc/terms/title> "Vehicle Types"@en .
```

Not recommended for hand-authoring. Convert from Turtle/JSON-LD using `rapper`, `riot` (Jena), or `rdflib` (Python).

---

## Format Selection Guide

| Criterion         | Turtle | JSON-LD | RDF/XML | N-Triples |
|-------------------|--------|---------|---------|-----------|
| Human readability | Best   | Good    | Poor    | Poor      |
| Web API friendly  | Low    | Best    | Low     | Low       |
| Streaming / big   | No     | No      | No      | Best      |
| Hand-authoring    | Best   | Good    | Poor    | Poor      |
| Recommendation    | Yes    | Yes     | Legacy  | Niche     |
