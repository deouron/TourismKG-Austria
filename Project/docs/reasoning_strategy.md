# Reasoning Strategy and Scalability (LO6)

**Project:** TourismKG Austria  
**KG stack:** Apache Jena Fuseki 5.3 · Python rule engine · SPARQL 1.1

---

## 1. Reasoning approach chosen: Materialisation (forward chaining)

The project uses **rule-based materialisation** rather than query-time inference.
Derived facts are computed once and stored as explicit RDF triples in the triple store.

| Property | Value |
|----------|-------|
| Approach | Forward chaining — rules fire at load/update time |
| Storage | Derived triples stored in the same Fuseki dataset as base data |
| Query cost | SPARQL queries hit pre-computed triples — O(1) lookup per fact |
| Inference engine | Custom Python (rule_engine.py) + SPARQL INSERT DATA |

---

## 2. Why materialisation, not query-time reasoning

### Alternative considered: query-time SPARQL CONSTRUCT

```sparql
-- Query-time: re-derive hasPeakSeason on every request
CONSTRUCT { ?r tkg:hasPeakSeason ?season }
WHERE {
  ?r a tkg:Region .
  { SELECT ?r (SUM(?w) AS ?winter) WHERE { ... FILTER(?m IN (12,1,2)) ... } GROUP BY ?r }
  { SELECT ?r (SUM(?s) AS ?summer) WHERE { ... FILTER(?m IN (6,7,8))  ... } GROUP BY ?r }
  BIND(IF(?winter > ?summer, "winter", "summer") AS ?season)
}
```

**Cost:** Every call to `/regions/{id}/explain` would execute 5 nested subqueries
over 1 620 observations (or more as the KG grows).  
At 9 regions × 15 years × 12 months = 1 620 rows, one such query takes ~200 ms.
With 5 rules and 9 regions, a full inference pass takes ~9 s on each request.

### Chosen approach: materialise once at update time

```
Rules fire:  O(R × N)   where R = rules, N = observations
Query time:  O(1)       — one triple lookup per derived fact
```

```python
# rules/apply_rules.py — fires once per KG update
results = run_all_rules(df)           # O(5 rules × 1620 obs) ≈ 50 ms
sparql_update(fuseki, insert_query)   # write 24 triples
```

Then at query time:
```sparql
-- O(1) — no joins, no aggregation
SELECT ?label WHERE {
  ?r tkg:hasPeakSeason "winter" ; rdfs:label ?label .
}
```

---

## 3. Complexity analysis

| Step | Operation | Time complexity | Our scale |
|------|-----------|----------------|-----------|
| Initial rule materialisation | 5 rules × 1 620 obs | O(R × N) | ~50 ms |
| Incremental update (new month) | 5 rules × 1 620+9 obs | O(R × N) | ~55 ms |
| SPARQL query on derived facts | Hash lookup in Fuseki | O(1) | < 5 ms |
| Full KG reload | Parse + index 9 791 triples | O(T) | ~1 s |

**Key insight:** materialisation decouples reasoning cost from query frequency.
If 10 000 users query `/regions/top` per day, each query hits pre-computed
triples — no repeated aggregation over raw observations.

---

## 4. Scalability to larger KGs

The current KG has 9 regions × 15 years = 1 620 observations.
If the scope expanded to:

| Scenario | Observations | Materialisation time | Query time |
|----------|-------------|----------------------|------------|
| Current (9 regions × 15 yr) | 1 620 | ~50 ms | < 5 ms |
| NUTS-3 (35 regions × 15 yr) | 6 300 | ~200 ms | < 5 ms |
| All municipalities (2 100 × 15 yr) | 378 000 | ~12 s | < 5 ms |
| With weekly granularity (×52) | 19.7 M | ~10 min | < 5 ms |

For very large scales, the materialisation step can be parallelised per region
or offloaded to a batch job triggered by the Statistik Austria monthly release.

---

## 5. Incremental update strategy

`evolution/update_kg.py` implements a **minimal diff update** pattern:

```
1. Validate new batch                  O(new_rows)
2. INSERT new Observation triples      O(new_rows × 6 props)
3. DELETE derived facts for all regions:  O(R × DERIVED_PROPS)   — 9 × 5 = 45 ops
4. Re-run all rules on merged dataset  O(R × (N + new_rows))
5. INSERT fresh derived triples        O(R × 9 regions)
```

This avoids a full KG rebuild for a single new month.
Step 3 and 5 are cheap because we only have 9 region entities and 5 derived properties.

---

## 6. SPARQL CONSTRUCT as rule documentation

Although rules are executed in Python (for testability and complex aggregations),
each rule is also documented as a SPARQL CONSTRUCT in `rules/tourism_rules.sparql`.
This serves two purposes:

1. **Portability:** any SPARQL 1.1 engine can execute the simpler rules directly
   (e.g. Stardog, GraphDB, Virtuoso), without the Python layer.

2. **Transparency:** the CONSTRUCT query is human-readable rule documentation.
   An examiner or auditor can verify the rule logic independently of the Python code.

```sparql
-- From tourism_rules.sparql — WinterPeak rule as CONSTRUCT
CONSTRUCT { ?r tkg:hasPeakSeason "winter" }
WHERE {
  ?r a tkg:Region .
  { SELECT ?r (SUM(?stays) AS ?winter_stays) WHERE {
      ?obs tkg:forRegion ?r ; tkg:inMonth ?m ; tkg:hasOvernightStays ?stays .
      FILTER(?m IN (12, 1, 2))
    } GROUP BY ?r }
  { SELECT ?r (SUM(?stays) AS ?summer_stays) WHERE {
      ?obs tkg:forRegion ?r ; tkg:inMonth ?m ; tkg:hasOvernightStays ?stays .
      FILTER(?m IN (6, 7, 8))
    } GROUP BY ?r }
  FILTER(?winter_stays > ?summer_stays)
}
```

---

## 7. Trade-offs and limitations

| Trade-off | Description |
|-----------|-------------|
| **Staleness** | Derived facts become stale if new data arrives without re-running rules. Mitigated by `evolution/update_kg.py` which always re-materialises after each insert. |
| **Storage overhead** | Derived triples consume extra storage (24 triples in current KG — negligible). At municipality scale with 10 rules × 2100 regions = 21 000 derived triples — still minor. |
| **GrowthHotspot requires history** | The GrowthHotspot rule needs ≥2 consecutive years of data. For a brand-new region with one month of data, the rule cannot fire. This is documented in the rule engine and handled gracefully. |
| **No OWL entailment** | The KG does not use OWL-based reasoning (rdfs:subClassOf, owl:equivalentClass). This is intentional — OWL reasoning adds runtime overhead and is not needed for the analytics use cases of this project. |

---

## 8. Summary

The chosen strategy — **materialise rules at update time, serve pre-computed facts at query time** — gives:

- O(1) query latency on all derived facts
- Predictable update cost independent of query load
- Full explainability: every derived triple has a trace in `docs/explanation_traces.json`
- Clean separation: reasoning is a batch step, queries are pure data retrieval
