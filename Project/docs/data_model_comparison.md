# Data Model Comparison — TourismKG Austria (LO4)

This document compares three data modelling paradigms — **Relational (SQL)**, **Property Graph (Neo4j)**, and **RDF/OWL (Fuseki / SPARQL)** — through the lens of five concrete requirements from this project.

---

## Requirements

The KG must support: (1) multi-property filter across derived labels (*which regions have winter peak AND high capacity pressure?*), (2) rule transparency (*why was this region labelled a GrowthHotspot?*), (3) time-series aggregation, (4) similarity traversal, and (5) incremental monthly updates without a full reload.

---

## Relational model (SQL)

The schema needs four tables: `regions`, `observations`, `derived_labels` (one column per rule output), and `region_similarity`. SQL handles aggregation queries (3) naturally — `GROUP BY`, `SUM`, `AVG` are first-class operations with decades of index optimisation behind them. BI tools integrate directly.

The weaknesses are structural. `derived_labels` is a wide, sparse table — every new rule adds a column and requires `ALTER TABLE`. There is no built-in concept of *derived* vs. *asserted* facts, so explanation traces (2) must live in a separate `derivation_log` table tightly coupled to application code. Similarity traversal (4) requires a 3-way JOIN across `region_similarity`, `regions`, and `derived_labels` — in the KG the same question is two triple patterns with no joins. Incremental updates (5) work at the row level but the logic for which derived facts depend on which observations is entirely in application code — SQL has no rule propagation.

---

## Property Graph model (Neo4j / Cypher)

The schema uses `:Region` nodes (with derived labels as inline properties), `:Observation` nodes, `FOR_REGION` edges, and weighted `IS_SIMILAR_TO` edges. Multi-hop traversal (4) is idiomatic in Cypher (`MATCH (r)-[:IS_SIMILAR_TO*2]->(peer)`), and derived labels on nodes make filter queries (1) concise without joins. Neo4j Browser provides visual graph exploration out of the box.

The main weaknesses are schema openness and provenance. Property graphs use a closed vocabulary — adding a new rule output means updating all 9 `:Region` nodes across the graph. There is no standard mechanism for provenance: distinguishing derived from asserted facts requires a custom `:Derivation` node schema with no interoperability guarantee (2). Regions use opaque internal IDs rather than dereferenceable IRIs, which blocks linking to external datasets (e.g. Wikidata). SPARQL's `SERVICE` clause for federated queries has no Cypher equivalent — cross-graph queries require ETL.

---

## RDF / OWL model (Fuseki / SPARQL)

The schema uses two node types (`tkg:Region` and `tkg:Observation`) connected by `tkg:forRegion`. Derived rule labels are plain triples on the Region node; similarity links are `tkg:isSimilarTo` triples inserted by the embedding pipeline.

```turtle
data:region_w967
    a tkg:Region ; rdfs:label "Tyrol <AT33>" ;
    tkg:hasPeakSeason "winter" ; tkg:hasCapacityPressure "high" ;
    tkg:isSimilarTo data:region_w965 .
```

For requirement (1), all labels are first-class predicates — the query is two triple patterns with a FILTER, no joins, and adding a new rule predicate requires zero schema changes. For (2), `apply_rules.py` is the single source of derived triples; all triples for a region are retrievable with `SELECT ?p ?v WHERE { data:region_w967 ?p ?v . }`. Similarity traversal (4) is two triple patterns. Incremental updates (5) use surgical `DELETE WHERE` + `INSERT DATA` at the triple level, which is exactly the pattern used in `evolution/update_kg.py`.

RDF has real weaknesses here: Turtle syntax is verbose (mitigated — humans never write raw Turtle, the ETL generates it), aggregation queries are more verbose than SQL (mitigated — SPARQL 1.1 `GROUP BY` / `SUM` / `AVG` cover all queries in this project), and embedding/ML requires an external step (mitigated — PyKEEN results are inserted back as `tkg:isSimilarTo` triples).

---

## Why RDF was chosen

Three requirements were decisive:

**Rule-derived labels as first-class facts.** The 24 triples produced by the rules engine are queryable via the same SPARQL SELECT as base observations. In SQL they would be nullable columns with no standard provenance; in Neo4j they would be node properties with an ad-hoc derivation scheme. In RDF they are simply more triples.

**Schema extensibility without migration.** The project grew in four stages (ETL → rules → embeddings → evolution). At each stage new predicates were added without touching existing data — no `ALTER TABLE`, no batch node-property update across all Region nodes.

**Unified query surface.** The ETL pipeline, rules engine, embedding insertion, REST API, and evolution pipeline all communicate through one protocol: SPARQL over HTTP to Fuseki. No ORM, no graph driver, no intermediate CSV export between pipeline stages.

SQL would have outperformed RDF on pure time-series aggregations, but those are straightforward `GROUP BY` queries that SPARQL 1.1 handles well. A property graph would have made similarity traversal marginally more concise, but at the cost of schema openness and provenance support.

---

