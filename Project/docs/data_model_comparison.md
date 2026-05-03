# Data Model Comparison — TourismKG Austria (LO4)

This document compares three data modelling paradigms — **Relational (SQL)**, **Property Graph (Neo4j / Cypher)**, and **RDF/OWL (Apache Jena Fuseki / SPARQL)** — using the Austrian tourism data as a concrete running example. The goal is to show why RDF was chosen for this project and where each approach falls short for the requirements.

---

## 1. The data and the core requirements

The project integrates two Statistik Austria datasets:

- Monthly overnight stays and arrivals per Bundesland, 2010–2024 (1 620 aggregate rows)
- Rule-derived labels per region: `SeasonalRegion`, `WinterPeak`, `GrowthHotspot`, `CapacityPressure`
- Embedding-derived links: `tkg:isSimilarTo` between regions

Key query requirements:

1. **Multi-property filter across derived labels** — *"Which regions have a winter peak AND high capacity pressure?"*
2. **Rule transparency** — *"Why was this region labelled a GrowthHotspot?"*
3. **Time-series aggregation** — *"Annual overnight stays per region 2010–2024"*
4. **Similarity traversal** — *"Which regions are structurally similar to Vienna?"*
5. **Incremental updates** — *"Add one month of new data without reloading everything"*

---

## 2. Relational model (PostgreSQL / SQL)

### Schema

```sql
CREATE TABLE regions (
    region_id   VARCHAR(10) PRIMARY KEY,  -- 'w967'
    label       TEXT,                     -- 'Tyrol <AT33>'
    nuts_code   CHAR(4)                   -- 'AT33'
);

CREATE TABLE observations (
    obs_id      SERIAL PRIMARY KEY,
    region_id   VARCHAR(10) REFERENCES regions(region_id),
    year        SMALLINT,
    month       SMALLINT,
    overnight_stays  BIGINT,
    arrivals         BIGINT
);

CREATE TABLE derived_labels (
    region_id           VARCHAR(10) REFERENCES regions(region_id),
    is_seasonal_region  BOOLEAN,
    has_peak_season     VARCHAR(10),   -- 'winter' | 'summer'
    is_growth_hotspot   BOOLEAN,
    has_capacity_pressure VARCHAR(4)   -- 'high' | NULL
);

CREATE TABLE region_similarity (
    region_a  VARCHAR(10) REFERENCES regions(region_id),
    region_b  VARCHAR(10) REFERENCES regions(region_id),
    score     FLOAT
);
```

### Strengths

| Strength | Detail |
|----------|--------|
| Mature tooling | Decades of optimisation; excellent index support for range queries on `year`, `month` |
| Simple aggregations | `GROUP BY`, `SUM`, `AVG` are first-class SQL operations |
| ACID transactions | Safe concurrent updates; mature migration tooling |
| Wide ecosystem | BI tools (Tableau, Power BI) connect directly |

### Weaknesses for this project

**Requirement 1 — multi-property filter across derived labels:**
```sql
SELECT r.label
FROM regions r
JOIN derived_labels d ON r.region_id = d.region_id
WHERE d.has_peak_season = 'winter'
  AND d.has_capacity_pressure = 'high';
```
This works, but `derived_labels` is a wide, sparse table. Every new rule adds a column. Extending the schema requires `ALTER TABLE` and a migration — in RDF this is just a new predicate.

**Requirement 2 — rule transparency:**
SQL has no built-in concept of *derived* vs. *asserted* facts. The explanation trace (input values, thresholds, rule name) must be stored in a separate `derivation_log` table that is tightly coupled to application code. There is no standard way to query "how was this value computed".

**Requirement 4 — similarity traversal:**
Finding similar regions and then getting the rule labels of the neighbours requires:
```sql
SELECT n.label, d.has_peak_season, d.is_growth_hotspot
FROM region_similarity s
JOIN regions n ON s.region_b = n.region_id
JOIN derived_labels d ON n.region_id = d.region_id
WHERE s.region_a = 'w969'
ORDER BY s.score DESC
LIMIT 5;
```
This is a 3-way JOIN over three tables. In the KG the same question is a two-hop triple pattern with no joins.

**Requirement 5 — incremental updates with rule re-execution:**
Deleting "old derived facts for affected regions and reinserting fresh ones" requires:
```sql
UPDATE derived_labels SET ... WHERE region_id IN (...);
```
The logic for *which* facts are derived from *which* rows is hardcoded in application code. SQL has no native support for rule propagation.

---

## 3. Property Graph model (Neo4j / Cypher)

### Schema

```cypher
// Nodes
(:Region {id: "w967", label: "Tyrol <AT33>", nutsCode: "AT33",
          peakSeason: "winter", isSeasonalRegion: true,
          isGrowthHotspot: false, capacityPressure: "high"})

(:Observation {year: 2023, month: 7,
               overnightStays: 4821034, arrivals: 1109582})

// Edges
(obs:Observation)-[:FOR_REGION]->(r:Region)
(r1:Region)-[:IS_SIMILAR_TO {score: 0.88}]->(r2:Region)
```

### Strengths

| Strength | Detail |
|----------|--------|
| Natural graph traversal | `MATCH (r)-[:IS_SIMILAR_TO*2]->(peer)` — multi-hop is idiomatic |
| Inline properties | Derived labels live directly on `:Region` nodes — no joins |
| Visual exploration | Neo4j Browser renders the graph visually out-of-the-box |
| Cypher readability | Queries are readable and pattern-based |

### Weaknesses for this project

**Schema heterogeneity:**  
Property graphs use a closed, application-defined label/property vocabulary. Adding a new rule output means updating all `:Region` nodes. In RDF, any triple `(region, newPredicate, value)` can be asserted without any schema change — the ontology is open by default.

**No standard for rule derivation / provenance:**  
Property graphs have no equivalent of RDF reification or named graphs for distinguishing asserted facts from derived facts. Provenance (which rule fired, with which evidence) is typically stored as node properties or separate `:Derivation` nodes — an ad-hoc pattern with no interoperability guarantees.

**Requirement 2 — "why was this label assigned?":**
```cypher
MATCH (r:Region {id: "w967"})-[:DERIVED_BY]->(d:Derivation)
RETURN d.ruleName, d.evidence
```
This requires a custom `:Derivation` node schema. There is no standard querying mechanism for provenance in property graphs.

**No standard for linked data / interoperability:**  
Property graphs use opaque internal node IDs. IRIs in RDF allow regions to be globally identified (e.g. `tkg:region_w967` could be linked to Wikidata `wd:Q42308`). This is essential if the KG is later extended with external datasets.

**Cypher ≠ SPARQL Federation:**  
SPARQL supports federated queries (`SERVICE` clause) across remote endpoints. Property graphs have no equivalent — cross-graph queries require ETL.

---

## 4. RDF / OWL model (Apache Jena Fuseki / SPARQL)

### Schema (Turtle excerpt)

```turtle
@prefix tkg:  <http://tourismkg.at/ontology#> .
@prefix data: <http://tourismkg.at/data#> .

data:region_w967
    a               tkg:Region ;
    rdfs:label      "Tyrol <AT33>" ;
    tkg:nutsCode    "AT33" ;
    tkg:hasPeakSeason       "winter" ;
    tkg:isSeasonalRegion    "true" ;
    tkg:hasCapacityPressure "high" ;
    tkg:isSimilarTo         data:region_w965 .   # TransE embedding result

data:obs_w967_2023_07
    a                     tkg:Observation ;
    tkg:forRegion         data:region_w967 ;
    tkg:inYear            "2023"^^xsd:integer ;
    tkg:inMonth           "7"^^xsd:integer ;
    tkg:hasOvernightStays "4821034"^^xsd:integer ;
    tkg:hasArrivals       "1109582"^^xsd:integer .
```

### Strengths for this project

**Requirement 1 — multi-property filter across derived labels:**
```sparql
SELECT ?label WHERE {
  ?r tkg:hasPeakSeason ?ps ; tkg:hasCapacityPressure ?cp ; rdfs:label ?label .
  FILTER(STR(?ps) = "winter") FILTER(STR(?cp) = "high")
}
```
All labels are first-class triple predicates. No joins. Adding a new derived predicate requires zero schema changes.

**Requirement 2 — rule transparency:**  
The explanation trace is stored in `docs/explanation_traces.json` and referenced by IRI. The SPARQL endpoint can return all triples for a region node in one query:
```sparql
SELECT ?p ?v WHERE { data:region_w967 ?p ?v . }
```
The distinction between asserted triples (ETL) and derived triples (rules) is maintained by the materialization pipeline: `apply_rules.py` is the single source for derived facts.

**Requirement 4 — similarity traversal + label combination:**
```sparql
SELECT ?peerLabel ?peakSeason WHERE {
  data:region_w969 tkg:isSimilarTo ?peer .
  ?peer rdfs:label ?peerLabel ;
        tkg:hasPeakSeason ?peakSeason .
}
```
Two triple patterns, no joins — the graph structure is the index.

**Requirement 5 — incremental updates:**  
SPARQL UPDATE supports surgical changes:
```sparql
DELETE WHERE { data:region_w967 tkg:isGrowthHotspot ?v . }
INSERT DATA  { data:region_w967 tkg:isGrowthHotspot "true" . }
```
`evolution/update_kg.py` uses exactly this pattern: delete old derived triples for affected regions, re-run rules, insert fresh ones — without touching any other region.

**Open-world assumption and schema evolution:**  
New predicates can be added at any time. When the bed-capacity dataset was introduced to compute `CapacityPressure`, no migration was needed — new triples were simply inserted alongside existing ones.

### Weaknesses of RDF for this project

| Weakness | Mitigation used |
|----------|----------------|
| Verbose syntax (Turtle, N-Triples) | Handled in ETL pipeline — humans never write raw Turtle |
| Aggregations are more verbose than SQL | SPARQL 1.1 `GROUP BY` / `SUM` / `AVG` are supported; for complex analytics Python + pandas post-processes SPARQL results |
| No native matrix operations | Embeddings computed outside the KG (PyKEEN), results inserted back as triples |
| Steeper learning curve than SQL | Acceptable given the course context |

---

## 5. Head-to-head comparison

| Criterion | Relational (SQL) | Property Graph (Neo4j) | RDF / OWL (Fuseki) |
|-----------|-----------------|----------------------|-------------------|
| **Schema evolution** | Requires ALTER TABLE | Flexible node properties | Open by default — new predicates at any time |
| **Multi-hop traversal** | JOINs; verbose | Idiomatic (`*` paths) | Idiomatic (triple patterns) |
| **Derived fact provenance** | No standard | Ad-hoc `:Derivation` nodes | Reification / named graphs (not used here) |
| **Rule-based reasoning** | None | None | OWL/SWRL entailment; or materialisation (used here) |
| **Global identity (IRIs)** | No | No (internal IDs) | Yes — every entity has a dereferenceable IRI |
| **Federated queries** | No | No | SPARQL `SERVICE` clause |
| **Incremental updates** | `UPDATE` / `DELETE` | Node property update | `DELETE WHERE` + `INSERT DATA` — surgical triple-level edits |
| **Aggregation syntax** | Excellent (SQL) | Good (Cypher) | Adequate (SPARQL 1.1 `GROUP BY`) |
| **BI tool integration** | Excellent | Limited | Limited (REST / SPARQL) |
| **Embedding / ML integration** | via ORM | via driver | via Python + triple insertion |
| **Open-world assumption** | Closed | Closed | Open — absence of triple ≠ false |

---

## 6. Why RDF was chosen for TourismKG Austria

Three requirements made RDF the right choice and the alternatives inadequate:

1. **Rule-derived labels as first-class facts.**  
   The rules engine produces 24 new triples that must be queryable alongside base observations. In SQL these would be nullable columns in a wide table; in a property graph they would be node properties with no standard provenance. In RDF they are simply more triples — same data model, same query mechanism.

2. **Schema extensibility without migration.**  
   The project grew incrementally (ETL → rules → embeddings → evolution). At each step new predicates were added without touching existing data. An SQL schema would have required four ALTER TABLE migrations; a property graph would have required node property additions across all 9 Region nodes.

3. **Unified query surface.**  
   The FastAPI service, the rule engine, the embedding insertion, and the evolution pipeline all communicate through one mechanism: SPARQL over HTTP to Fuseki. No ORM, no graph driver, no CSV export is needed between pipeline stages. This is only possible because RDF provides a standard, self-describing data model.

A relational model would have performed better for pure time-series aggregations (Q1, Q3), but those are simple `GROUP BY` queries that SPARQL 1.1 handles well. A property graph would have made similarity traversal (Q8) slightly more concise, but it would have sacrificed schema openness and federated query capability.

---

*Artifact:* `docs/data_model_comparison.md`  
*LO covered:* LO4 — Data model comparison (basic proficiency)
