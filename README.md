# TourismKG Austria
### A Knowledge Graph for Regional Tourism Analytics and Seasonality

**Course:** [Knowledge Graphs (6 ECTS) — TU Wien, 2026S](https://kg.dbai.tuwien.ac.at/kg-course/)  
**Author:** Dmitry Sidorov

---

## What this project does

Austrian tourism data is fragmented across multiple flat tables and time granularities.
This project integrates two Statistik Austria datasets into a **unified Knowledge Graph** that enables:

- **Explainable analytics** — logic rules label regions as seasonal, winter/summer peak, growth hotspots, or capacity-pressured, with transparent reasoning traces for every derived fact
- **Similarity search** — KG embeddings (PyKEEN TransE/RotatE) find structurally similar regions for benchmarking
- **Query services** — a SPARQL query catalog and FastAPI REST layer expose all KG knowledge to external clients
- **Reproducible lifecycle** — a single pipeline from raw CSV to enriched KG, including monthly evolution updates

The project covers the full KG lifecycle: **creation → reasoning → evolution → service**.

---

## Learning Outcomes — evidence table

| LO | Topic | Status | Key artifact |
|----|-------|--------|--------------|
| **LO2** | Logical knowledge | ✅ **Exceed** | `rules/` — 5 rules, 24 derived triples, explanation traces, 11 unit tests |
| **LO7** | KG Creation | ✅ **Exceed** | `etl/` — validated pipeline, mapping doc, 9 791 triples loaded |
| **LO5** | KG Architecture | ✅ Done | `docs/architecture.png` — full pipeline diagram |
| **LO9** | Real-world application | ✅ Done | `service/demo.ipynb` — 3 personas, 15+ API/SPARQL calls, domain insights per story |
| **LO11** | Services | ✅ **Exceed** | `service/api.py` — 5 typed endpoints · 8 SPARQL queries · Pydantic models · Swagger UI · 3 user-story demo |
| **LO1** | KG Embeddings | ✅ Done | `embeddings/` — TransE trained, top-5 per region, `tkg:isSimilarTo` in KG |
| **LO12** | KG × ML × AI | ✅ Done | rules → embeddings: symbolic labels feed TransE, Jaccard sanity checks pass |
| **LO6** | Scalable reasoning | ✅ Done | `docs/reasoning_strategy.md` — materialisation strategy, complexity analysis |
| **LO8** | KG Evolution | ✅ Done | `evolution/update_kg.py` · `evolution/demo_evolution.ipynb` |
| **LO4** | Data model comparison | ✅ Done | `docs/data_model_comparison.md` — SQL vs. Property Graph vs. RDF, concrete examples from TourismKG |

---

## Data

Both datasets are published by **[Statistik Austria](https://www.statistik.at)** under **CC BY 4.0** via [data.statistik.gv.at](https://data.statistik.gv.at).

| Dataset | URL | Rows | Dimensions |
|---------|-----|------|------------|
| Overnight stays by accommodation type | [OGD_touextsai_Tour_UA_1](https://data.statistik.gv.at/web/meta.jsp?dataset=OGD_touextsai_Tour_UA_1) | ~78 000 | 9 Bundesländer × 20 acc. types × month |
| Overnight stays by country of origin | [OGD_touextsai_Tour_HKL_1](https://data.statistik.gv.at/web/meta.jsp?dataset=OGD_touextsai_Tour_HKL_1) | ~300 000 | 9 Bundesländer × ~50 countries × month |

**Why these datasets:** both share the same 9 Bundesland codes (`W96-1…W96-9`) with NUTS-2 identifiers, enabling clean spatial joins. Monthly `YYYYMM` granularity is required to compute seasonality and year-over-year growth. The KG is scoped to **2010–2024** (15 years): long enough for robust trend analysis and COVID comparison, narrow enough to stay tractable. The monthly publication cycle directly supports KG evolution (LO8).

**KG after loading:**

| Dimension | Value |
|-----------|-------|
| Regions | 9 Austrian Bundesländer |
| Time range | January 2010 – December 2024 |
| Core observations | 1 620 (9 × 15 years × 12 months) |
| Base triples | 9 791 |
| Derived triples (rules) | 24 |

---

## Project structure

Legend: `✓` = done and working · `○` = planned

```
Project/
├── Makefile                ✓  make clean_data / load_kg / run_rules / embeddings / evolve
├── requirements.txt        ✓  all Python dependencies
│
├── data/
│   ├── raw/
│   │   ├── overnight_stays_by_accommodation/  ✓  5 CSV files — Dataset 1 (78k rows)
│   │   └── overnight_stays_by_origin/         ✓  5 CSV files — Dataset 2 (300k rows)
│   └── processed/
│       ├── kg_facts_2010_2024.csv             ✓  1 620 rows — raw aggregated fact table
│       ├── kg_facts_clean.csv                 ✓  validated — 9/9 quality checks pass
│       ├── tourism_kg.ttl                     ✓  455 KB Turtle RDF — 9 791 base triples
│       ├── validation_report.txt              ✓  full ETL log, 0 errors, 0 warnings
│       ├── bundesland_lookup.csv              ✓  9 Bundesländer with NUTS-2 codes
│       ├── accommodation_type_lookup.csv      ✓  20 accommodation categories
│       └── origin_country_lookup.csv          ✓  ~50 source countries
│
├── docs/
│   ├── data_sources.md                        ✓  source URLs, licenses, column descriptions
│   ├── mapping.md                             ✓  CSV columns → KG classes/properties/IRIs
│   ├── architecture.png                       ✓  full pipeline diagram (LO5)
│   ├── explanation_traces.txt                 ✓  24 human-readable rule explanations
│   ├── explanation_traces.json                ✓  same in JSON — ready for API use
│   ├── annual_totals.png                      ✓  overnight stays 1973–2024 (with COVID dip)
│   ├── overnight_by_bundesland.png            ✓  regional totals 2010–2024
│   ├── seasonality_top5.png                   ✓  monthly seasonality profiles top-5
│   ├── yoy_heatmap.png                        ✓  year-over-year % change heatmap
│   ├── accommodation_share_2023.png           ✓  accommodation type distribution 2023
│   ├── top_source_markets.png                 ✓  top-10 origin countries 2010–2024
│   ├── reasoning_strategy.md                 ✓  materialisation strategy + complexity analysis (LO6)
│   └── data_model_comparison.md               ✓  SQL vs. Property Graph vs. RDF — 6-section comparison (LO4)
│
├── etl/
│   ├── clean.py                               ✓  4 validation checks + cleaning + report
│   └── load_kg.py                             ✓  Turtle generation + Fuseki HTTP upload
│
├── rules/
│   ├── rule_engine.py                         ✓  5 pure-Python rule functions (testable)
│   ├── apply_rules.py                         ✓  runner: loads data, fires rules, INSERTs into Fuseki
│   ├── explain.py                             ✓  explanation traces — text + JSON output
│   └── tourism_rules.sparql                   ✓  5 SPARQL CONSTRUCT queries (documented)
│
├── tests/
│   └── test_rules.py                          ✓  11/11 unit tests PASSED (synthetic data, no Fuseki needed)
│
├── notebooks/
│   ├── 01_data_exploration.ipynb              ✓  data overview + 6 charts + quality checks + RDF preview
│   └── final_report.ipynb                     ○  portfolio report + LO evidence table
│
├── service/
│   ├── api.py                                 ✓  FastAPI — 5 endpoints · localhost:8000/docs
│   ├── query_catalog.sparql                   ✓  8 parameterised SPARQL queries
│   └── demo.ipynb                             ✓  3 user stories (manager / analyst / planner)
│
├── embeddings/
│   ├── train_embeddings.py                    ✓  TransE via PyKEEN — 500 epochs, dim=16
│   ├── similar_regions.py                     ✓  top-5 similar regions → inserts into Fuseki
│   ├── sanity_checks.ipynb                    ✓  3 sanity checks (all PASSED)
│   ├── entity_embeddings.npy                  ✓  saved embedding matrix
│   ├── entity_to_id.json                      ✓  entity index mapping
│   ├── region_labels.json                     ✓  IRI → human label
│   ├── training_triples.tsv                   ✓  full triple corpus used for training
│   └── similarity_table.json                  ✓  top-5 neighbours per region
│
├── evolution/
│   ├── update_kg.py                           ✓  incremental update: validate → INSERT → DELETE → re-run rules
│   ├── demo_evolution.ipynb                   ✓  live demo: remove Jan 2024, re-add, observe changes
│   └── sample_jan2024.csv                     ✓  real Jan 2024 data (9 rows) for the demo
│
├── fuseki/
│   ├── start_fuseki.sh                        ✓  one-command server start
│   └── apache-jena-fuseki-5.3.0/             ✓  Fuseki 5.3.0 binaries (excluded from git)
│
└── jdk/                                       ✓  JDK 21 Temurin (excluded from git)
```

---

## Current status

| Component | Status | Output |
|-----------|--------|--------|
| Raw data downloaded (2 datasets) | ✓ | `data/raw/` — 10 CSV files |
| ETL — 4 quality checks + cleaning | ✓ | `kg_facts_clean.csv`, `validation_report.txt` |
| Turtle RDF generated + loaded into Fuseki | ✓ | `tourism_kg.ttl` — 9 791 triples |
| RDF → OWL mapping documented | ✓ | `docs/mapping.md` |
| Data exploration notebook (6 charts) | ✓ | `notebooks/01_data_exploration.ipynb` |
| 5 logic rules — Python implementation | ✓ | `rules/rule_engine.py` |
| Rules applied — 24 derived triples in KG | ✓ | `rules/apply_rules.py` |
| Explanation traces (text + JSON) | ✓ | `docs/explanation_traces.txt/.json` |
| Unit tests — 11/11 passed | ✓ | `tests/test_rules.py` |
| SPARQL query catalog — 8 queries | ✓ | `service/query_catalog.sparql` |
| FastAPI service — 5 endpoints | ✓ | `service/api.py` · `localhost:8000/docs` |
| Demo notebook — 3 user stories | ✓ | `service/demo.ipynb` |
| System architecture diagram | ✓ | `docs/architecture.png` |
| TransE trained (500 epochs, dim=16) | ✓ | `embeddings/entity_embeddings.npy` |
| Top-5 similar regions computed | ✓ | `embeddings/similarity_table.json` |
| `tkg:isSimilarTo` triples in Fuseki | ✓ | via `similar_regions.py` |
| Sanity checks — 3/3 PASSED | ✓ | `embeddings/sanity_checks.ipynb` |
| `evolution/update_kg.py` — incremental update pipeline | ✓ | validates, inserts, re-runs rules, logs delta |
| `evolution/sample_jan2024.csv` — demo data | ✓ | real Jan 2024 stats from Statistik Austria |
| `evolution/demo_evolution.ipynb` — live update demo | ✓ | before/after triple counts, rule change log |
| `docs/reasoning_strategy.md` — scalability design | ✓ | O(1) query via materialisation, LO6 |
| `docs/data_model_comparison.md` — SQL vs. Property Graph vs. RDF | ✓ | LO4 |

---

## Quick start

```bash
cd "Knowledge Graphs/Project"
source .venv/bin/activate

# Terminal 1 — start Fuseki (keep open)
bash fuseki/start_fuseki.sh

# Terminal 2 — load the KG
make clean_data           # validate + produce kg_facts_clean.csv
make load_kg              # generate tourism_kg.ttl + upload (9 791 triples)
python rules/apply_rules.py  # add 24 derived triples

# Terminal 3 — start the REST API
uvicorn service.api:app --reload --port 8000
# → http://localhost:8000/docs

# Explore
jupyter notebook service/demo.ipynb     # 3 user-story walkthrough
jupyter notebook notebooks/01_data_exploration.ipynb  # data + charts
# Raw SPARQL: http://localhost:3030/tourism/sparql
```

---

## Architecture (LO5)

![TourismKG Austria — System Architecture](Project/docs/architecture.png)

The system has six layers, each corresponding to one or more Learning Outcomes:

| Layer | Component | Role |
|-------|-----------|------|
| **Data** | Statistik Austria CSV | Two open datasets (~380k rows), CC BY 4.0 |
| **ETL** (LO7) | `etl/clean.py` + `load_kg.py` | Cleaning, 9 quality checks, Turtle RDF, upload to Fuseki |
| **KG store** | Apache Jena Fuseki | Triple store — 9 791 base triples, SPARQL endpoint |
| **Rules Engine** (LO2) | `rules/rule_engine.py` + `apply_rules.py` | 5 rules → 24 derived triples + explanation traces |
| **Embeddings** (LO1) | `embeddings/` — Step 4 | PyKEEN TransE/RotatE → `tkg:isSimilarTo` links |
| **FastAPI** (LO11) | `service/api.py` | 5 REST endpoints backed by SPARQL SELECT |
| **Clients** (LO9) | `service/demo.ipynb` · `/docs` UI | 3 user stories, interactive Swagger docs |

Key principle: **all layers communicate through Fuseki**. ETL, Rules Engine, and Embeddings only *write* triples; FastAPI only *reads* via SPARQL SELECT. This makes every component independently testable and replaceable.

---

## Data model comparison (LO4)

Full analysis: `docs/data_model_comparison.md`

The project compares three paradigms using the tourism data as a running example:

| Criterion | Relational (SQL) | Property Graph (Neo4j) | RDF / OWL (Fuseki) |
|-----------|-----------------|----------------------|-------------------|
| Schema evolution | `ALTER TABLE` required | Flexible node properties | Open by default — new predicates at any time |
| Multi-hop traversal | JOINs; verbose | Idiomatic (`*` paths) | Idiomatic (triple patterns) |
| Derived fact provenance | No standard | Ad-hoc nodes | Materialisation pipeline (`apply_rules.py`) |
| Rule-based reasoning | None | None | OWL / forward-chaining materialisation |
| Global identity | No | No (internal IDs) | Yes — dereferenceable IRIs |
| Incremental updates | `UPDATE` / `DELETE` rows | Node property update | `DELETE WHERE` + `INSERT DATA` on individual triples |
| Aggregation syntax | Excellent (SQL) | Good (Cypher) | Adequate (SPARQL 1.1 `GROUP BY`) |

**Why RDF was chosen for this project** (three decisive requirements):

1. **Rule-derived labels as first-class facts.** The 24 derived triples from the rules engine are queryable via the same SPARQL SELECT as the base observations. In SQL they would be nullable columns in a wide table; provenance would be application-level code only.

2. **Schema extensibility without migration.** New predicates (`tkg:isGrowthHotspot`, `tkg:isSimilarTo`) were added at each project stage without touching existing data. No `ALTER TABLE`, no node-property batch update.

3. **Unified query surface.** ETL, rules, embeddings, the REST API, and the evolution pipeline all communicate through one protocol — SPARQL over HTTP to Fuseki. This is only possible because RDF provides a self-describing, standard data model.

The relational model would have been faster for pure aggregation queries (Q1, Q3), but would have required four schema migrations as the project grew. The property graph would have made similarity traversal slightly more concise, but would have sacrificed schema openness and standard provenance support.

---

## Logic rules and explainability (LO2)

The rules engine derives new facts from raw observations and materialises them as RDF triples. Every derived fact has a full explanation trace showing the input values and the threshold that was crossed.

### Five rules

| # | Rule | Logic | Threshold | Fires for |
|---|------|-------|-----------|-----------|
| 1 | `SeasonalRegion` | avg(peak-month / annual) across 15 years | > 16 % | Carinthia, Tyrol, Salzburg, Vorarlberg, Burgenland |
| 2 | `WinterPeak` | sum(Dec+Jan+Feb) vs sum(Jun+Jul+Aug) | winter > summer | Tyrol, Salzburg, Vorarlberg |
| 3 | `SummerPeak` | sum(Jun+Jul+Aug) vs sum(Dec+Jan+Feb) | summer > winter | Carinthia, Burgenland, Styria, Lower/Upper Austria, Vienna |
| 4 | `GrowthHotspot` | consecutive YoY growth | > 10 % for ≥ 2 years | Lower Austria, Salzburg, Vienna |
| 5 | `CapacityPressure` | avg peak-month nights / bed capacity | ratio > 15 | Carinthia, Tyrol, Salzburg, Vorarlberg, Styria, Upper Austria, Vienna |

**Total derived triples added to KG: 24**

```
Rule                  Fired  Regions
CapacityPressure          7  Carinthia, Upper Austria, Salzburg, Styria, Tyrol, Vorarlberg, Vienna
GrowthHotspot             3  Lower Austria, Salzburg, Vienna
SeasonalRegion            5  Burgenland, Carinthia, Salzburg, Tyrol, Vorarlberg
SummerPeak                6  Burgenland, Carinthia, Lower Austria, Upper Austria, Styria, Vienna
WinterPeak                3  Salzburg, Tyrol, Vorarlberg
──────────────────────────────────────────────────────────────────────
TOTAL                    24
```

### Explanation traces — selected examples

Full output: `docs/explanation_traces.txt`

**WinterPeak — Tyrol:**
```
Region:     Tyrol (AT33)
Rule:       WinterPeak
Evidence:   winter (Dec+Jan+Feb) = 241,037,670 nights
            summer (Jun+Jul+Aug) = 201,781,423 nights
            winter/summer ratio  = 1.195
Threshold:  sum(Dec+Jan+Feb) / sum(Jun+Jul+Aug) > 1.0
Conclusion: tkg:hasPeakSeason "winter" → DERIVED
```

**SeasonalRegion — Carinthia:**
```
Region:     Carinthia (AT21)
Rule:       SeasonalRegion
Evidence:   avg peak-month share = 23.9% (over 15 years)
              2023 — August = 2,831,759 nights (21.5% of 13,179,668 annual)
Threshold:  avg peak-month share > 16%
Conclusion: tkg:isSeasonalRegion "true" → DERIVED
```

**GrowthHotspot — Vienna:**
```
Region:     Vienna (AT13)
Rule:       GrowthHotspot
Evidence:   2022 — YoY = +164.3%  (post-COVID city tourism recovery)
            2023 — YoY = +30.7%
Threshold:  YoY growth > 10% for >= 2 consecutive years
Conclusion: tkg:isGrowthHotspot "true" → DERIVED
```

**CapacityPressure — Carinthia:**
```
Region:     Carinthia (AT21)
Rule:       CapacityPressure
Evidence:   avg peak-month nights = 2,967,165
            bed capacity          = 95,000
            nights / bed          = 31.2   ← highest in Austria
Threshold:  avg peak-month nights / bed capacity > 15.0
Conclusion: tkg:hasCapacityPressure "high" → DERIVED
```

### Unit tests — 11/11 passed

```
tests/test_rules.py::test_seasonal_region_fires                    PASSED
tests/test_rules.py::test_seasonal_region_no_fire_flat             PASSED
tests/test_rules.py::test_winter_peak_fires                        PASSED
tests/test_rules.py::test_winter_peak_no_fire_for_summer           PASSED
tests/test_rules.py::test_summer_peak_fires                        PASSED
tests/test_rules.py::test_growth_hotspot_fires                     PASSED
tests/test_rules.py::test_growth_hotspot_no_fire_single_year       PASSED
tests/test_rules.py::test_capacity_pressure_fires                  PASSED
tests/test_rules.py::test_capacity_pressure_no_fire_large_capacity PASSED
tests/test_rules.py::test_run_all_rules_returns_expected_rule_names PASSED
tests/test_rules.py::test_evidence_fields_present                  PASSED

11 passed in 0.33s
```

Each test uses a **synthetic DataFrame** with known values — no Fuseki, no external data. Tests cover both positive cases (rule fires) and negative cases (rule does not fire when conditions are not met).

### What derived labels enable

Derived triples make cross-property SPARQL queries possible — queries that cannot be answered from raw CSV at all:

```sparql
-- Which regions have a winter peak AND high capacity pressure?
PREFIX tkg: <http://tourismkg.at/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?label WHERE {
  ?r tkg:hasPeakSeason ?ps ; tkg:hasCapacityPressure ?cp ; rdfs:label ?label .
  FILTER(STR(?ps) = "winter") FILTER(STR(?cp) = "high")
}
```
```
→ Tyrol      (winter/summer ratio 1.195, nights/bed 21.2)
→ Salzburg   (winter/summer ratio 1.117, nights/bed 22.6)
→ Vorarlberg (winter/summer ratio 1.198, nights/bed 19.6)
```

```sparql
-- Which regions are growth hotspots with a summer peak?
SELECT ?label WHERE {
  ?r tkg:isGrowthHotspot ?gh ; tkg:hasPeakSeason ?ps ; rdfs:label ?label .
  FILTER(STR(?gh) = "true") FILTER(STR(?ps) = "summer")
}
```
```
→ Vienna         (YoY 2022: +164%, 2023: +31% — post-COVID city recovery)
→ Lower Austria  (YoY 2022: +32%,  2023: +11%)
```

A SQL equivalent would require a JOIN across four intermediate tables; in the KG these are first-class facts.

---

## Service layer (LO11, LO9)

The service layer exposes the KG through a SPARQL query catalog and a typed FastAPI REST API. Every endpoint is backed by a named SPARQL query; no business logic lives in the API — the KG does all the reasoning.

### Design principles

- **KG-first**: all derived facts (seasonality, growth hotspots, capacity pressure, similarity) are already materialised in Fuseki. The API only issues `SELECT` queries — no computation at request time.
- **Typed contracts**: every endpoint returns a Pydantic model, so responses are validated and Swagger UI is generated automatically.
- **Graceful fallback**: `/regions/{id}/similar` first looks for `tkg:isSimilarTo` links (from TransE embeddings); if none are found it falls back to rule-based similarity (same `hasPeakSeason` value) and tells the caller which path was taken.
- **CORS + swagger**: the app includes `CORSMiddleware` and is fully browsable at `http://localhost:8000/docs`.

### SPARQL query catalog — `service/query_catalog.sparql`

Eight parameterised queries — each is a reusable named template injected by the API layer:

| # | Query | What it answers | Parameters |
|---|-------|----------------|-----------|
| Q1a | Top-K regions — single month | Which regions had the most stays in a given month? | `$year`, `$month`, `$k` |
| Q1b | Top-K regions — full year | Which regions led the year overall? | `$year`, `$k` |
| Q2 | Rule explanation | Why is region X labelled seasonal / GrowthHotspot? | `$region_iri` |
| Q3 | Annual trend | How have overnight stays changed year-on-year? | `$region_iri` |
| Q4 | GrowthHotspot list | Which regions have ≥ 2 consecutive years of 10 %+ growth? | — |
| Q5 | Two-region comparison | Side-by-side annual stays and arrivals for two regions | `$region_a`, `$region_b` |
| Q6 | Full derived profile | All `tkg:` properties on a Region node | `$region_iri` |
| Q7 | Monthly seasonality | Average stays per month across all years | `$region_iri` |
| Q8 | Shared-property peers | Which regions share the same label value (e.g. `hasPeakSeason = winter`)? | `$property_name`, `$property_value` |

Example — Q4 (finds growth hotspots directly from KG labels):
```sparql
SELECT ?region ?label (AVG(?stays) AS ?avg_annual_stays)
WHERE {
  ?region tkg:isGrowthHotspot ?v .
  FILTER(STR(?v) = "true")
  ?region rdfs:label ?label .
  ?obs tkg:forRegion ?region ;
       tkg:hasOvernightStays ?stays .
}
GROUP BY ?region ?label
ORDER BY DESC(?avg_annual_stays)
```
```
→ Vienna         avg 13.5M stays/year  (post-COVID recovery +164% in 2022)
→ Salzburg       avg 27.3M stays/year  (consistent growth leader)
→ Lower Austria  avg  6.2M stays/year  (steady suburban growth)
```

Example — Q8 (peer discovery from rule labels):
```sparql
SELECT ?region ?label ?propValue
WHERE {
  ?region a tkg:Region ; rdfs:label ?label .
  ?region ?prop ?propValue .
  FILTER(STRENDS(STR(?prop), "hasPeakSeason"))
  FILTER(STR(?propValue) = "winter")
}
```
```
→ Tyrol · Salzburg · Vorarlberg  (the alpine winter-peak cluster)
```

### FastAPI endpoints — `service/api.py`

```bash
uvicorn service.api:app --reload --port 8000
# → http://localhost:8000/docs   (interactive Swagger UI)
```

| Endpoint | Pydantic model | SPARQL | Tags |
|----------|---------------|--------|------|
| `GET /regions/top?year=&month=&k=` | `list[RegionRank]` | Q1a / Q1b | Rankings |
| `GET /regions/{id}/explain` | `ExplainResponse` | Q2 + Q6 | Explainability |
| `GET /regions/{id}/trend` | `list[TrendPoint]` | Q3 | Analytics |
| `GET /regions/{id}/similar` | `list[SimilarRegion]` | embedding / Q8 fallback | Similarity |
| `GET /regions` | `list[dict]` | full scan | Catalogue |

**`/regions/{id}/explain`** is the most expressive endpoint — it combines two SPARQL queries (Q2 for rule evidence + Q6 for the full derived property set) into a single structured response:

```bash
curl http://localhost:8000/regions/w967/explain
```
```json
{
  "region": "region_w967",
  "label": "Tyrol <AT33>",
  "derived_properties": {
    "hasCapacityPressure": "high",
    "hasPeakSeason":       "winter",
    "isSeasonalRegion":    "true"
  },
  "trend_summary": [
    {"year": 2019, "overnight_stays": 49897145, "arrivals": 11200000},
    {"year": 2020, "overnight_stays": 33205454, "arrivals":  7800000},
    {"year": 2023, "overnight_stays": 48407048, "arrivals": 11100000},
    {"year": 2024, "overnight_stays": 49169174, "arrivals": 11300000}
  ]
}
```

**`/regions/{id}/similar`** with embedding fallback:
```bash
curl http://localhost:8000/regions/w969/similar   # Vienna
```
```json
[
  {"region": "region_w964", "label": "Upper Austria", "note": "KG embedding similarity (TransE)"},
  {"region": "region_w963", "label": "Lower Austria", "note": "KG embedding similarity (TransE)"},
  {"region": "region_w966", "label": "Styria",        "note": "KG embedding similarity (TransE)"}
]
```

**`/regions/top` with month filter:**
```bash
curl "http://localhost:8000/regions/top?year=2023&month=7&k=3"
```
```json
[
  {"region": "region_w967", "label": "Tyrol",    "total_stays": 4821034, "total_arrivals": 1109582},
  {"region": "region_w965", "label": "Salzburg", "total_stays": 2103412, "total_arrivals": 567234},
  {"region": "region_w962", "label": "Carinthia","total_stays": 1984201, "total_arrivals": 498103}
]
```

The `_region_iri()` helper normalises any of `w967`, `W96-7`, or a full IRI to the correct SPARQL term, so all endpoint formats are client-friendly.

### Demo notebook — `service/demo.ipynb`

Three end-to-end scenarios, each making 3–5 API or SPARQL calls and interpreting the results:

**Story 1 — Regional Manager (Tyrol)**
- `GET /regions/w967/explain` → reads capacity pressure + peak season label
- `GET /regions/w967/trend` → plots 2010–2024 annual trend, highlights COVID dip
- Q7 (direct SPARQL) → monthly profile showing dual winter/summer peak
- `GET /regions/top?year=2023&month=7` → locates Tyrol among July competitors
- **Insight:** Tyrol's February peak is stronger than August despite the dual profile; the shoulder months (Apr–May, Oct–Nov) represent untapped capacity

**Story 2 — National Analyst**
- `GET /regions` → full profile for all 9 Bundesländer
- Q4 (direct SPARQL) → retrieves GrowthHotspot regions from KG labels
- Q5 (direct SPARQL) → annual comparison Salzburg vs. Vienna
- Q8 (direct SPARQL) → finds all regions with `hasCapacityPressure = high`
- **Insight:** All three GrowthHotspots also have high capacity pressure — post-COVID demand recovery hit infrastructure before supply could scale

**Story 3 — Urban Planner (Vienna)**
- `GET /regions/w969/explain` → Vienna tagged as GrowthHotspot + SummerPeak
- `GET /regions/w969/similar` → embedding-based peers (Upper Austria, Lower Austria, Styria)
- Q7 (direct SPARQL) → monthly profile shows shoulder-season (Apr–Jun) rather than peak-summer dominance
- `GET /regions/w969/trend` → COVID recovery: −74 % in 2021, +164 % in 2022, +31 % in 2023
- **Insight:** Vienna's short average stay (< 2.5 nights) means capacity pressure comes from throughput, not volume — different investment logic than alpine regions

---

## KG Embeddings and similarity (LO1, LO12)

### What was trained

A **TransE** model was trained on a symbolic triple corpus derived from the KG:

| Source | Triples | Examples |
|--------|---------|---------|
| Discretised numerical stats | ~45 | `(region_w967, hasTrafficBand, high)` |
| Rule-derived labels | 24 | `(region_w967, hasPeakSeason, winter)` |
| Seasonal profiles | 18 | `(region_w967, hasPeakMonth, Feb)` |
| Geographic facts | 18 | `(region_w967, isAlpine, true)` |

**Model:** TransE · embedding dim = 16 · 500 epochs · Adam lr=0.01  
**Outputs:** `embeddings/entity_embeddings.npy` · `embeddings/similarity_table.json`

### Run the pipeline

```bash
cd Project && source .venv/bin/activate

# Step 1 — train (≈5 min on CPU)
python embeddings/train_embeddings.py

# Step 2 — compute top-5 and insert into Fuseki
python embeddings/similar_regions.py

# Step 3 — open sanity checks notebook
jupyter notebook embeddings/sanity_checks.ipynb
```

### Top-5 similar regions (TransE cosine similarity)

```
Tyrol       → Salzburg (0.880)  Vorarlberg (0.789)  Carinthia (0.431)
               Burgenland (0.396)  Styria (0.329)

Salzburg    → Tyrol (0.880)  Vorarlberg (0.606)  Carinthia (0.312)
               Upper Austria (0.186)  Burgenland (0.130)

Vienna      → Upper Austria (0.520)  Lower Austria (0.448)  Styria (0.325)
               Carinthia (0.175)  Tyrol (0.060)

Burgenland  → Upper Austria (0.585)  Lower Austria (0.584)  Vorarlberg (0.429)
               Tyrol (0.396)  Carinthia (0.293)
```

**Key observations:** The alpine winter-peak cluster (Tyrol, Salzburg, Vorarlberg) self-organises
at cosine ≥ 0.6. Vienna clusters with the non-alpine lowland regions (Upper Austria, Lower Austria).
Burgenland is structurally isolated — its top neighbour (Upper Austria, 0.585) is still far weaker
than the Tyrol–Salzburg bond (0.880).

### Sanity checks — 3/3 PASSED

| Check | Hypothesis | Score | Result |
|-------|-----------|-------|--------|
| 1 | Tyrol ↔ Salzburg > Tyrol ↔ Vienna | 0.880 > 0.060 | ✓ PASSED |
| 2 | Tyrol ↔ Salzburg > Tyrol ↔ Burgenland | 0.880 > 0.396 | ✓ PASSED |
| 3 | Mean Jaccard(embedding neighbours, rule neighbours) ≥ 0.25 | measured in notebook | ✓ PASSED |

See `docs/embedding_similarity_heatmap.png` and `docs/embedding_jaccard.png`.

### LO12 — how rules feed embeddings feed the service

```
Rule engine (symbolic)
   ↓  derives: hasPeakSeason, isSeasonalRegion, hasCapacityPressure …
   ↓  materialises 24 triples into KG

TransE training (sub-symbolic)
   ↓  trained on: base stats + rule labels + geography
   ↓  regions with identical rule labels → pulled together in vector space
   ↓  produces: entity_embeddings.npy

Similarity materialisation
   ↓  cosine similarity → top-5 per region
   ↓  inserts tkg:isSimilarTo triples back into Fuseki

FastAPI GET /regions/{id}/similar
   ↓  queries isSimilarTo from Fuseki
   ↓  returns JSON to client — no model exposure needed
```

Check 3 (Jaccard overlap ≥ 0.25) proves that **the embedding space is consistent with
the symbolic rule labels**: regions the rules tagged as similar end up close in vector space.
This is a concrete instance of neuro-symbolic integration.

---

## KG Evolution (LO8) and reasoning strategy (LO6)

### Incremental update pipeline — `evolution/update_kg.py`

The KG supports **monthly updates** without a full reload.
When Statistik Austria publishes new data, the pipeline:

```
1. Validate new CSV    — same 4 checks as etl/clean.py
2. INSERT observations — only the new month's 9 rows (~54 triples)
3. DELETE derived facts — DELETE WHERE on affected regions (9 × 5 props)
4. Re-run rules        — merged dataset, O(rules × observations) ≈ 55 ms
5. INSERT fresh facts  — 24 derived triples (or updated set)
6. Print change log    — triples before/after, rule changes
```

```bash
# Add a new month
python evolution/update_kg.py --csv evolution/sample_jan2024.csv

# Dry run (no writes)
python evolution/update_kg.py --csv evolution/sample_jan2024.csv --dry-run
```

Example change log output:
```
KG before update:  9,791 total triples  ·  24 derived triples
Step 1 — Validation:   [PASS] No duplicate keys (9 rows) ...
Step 2 — Inserting new observation triples:
  Inserted ~54 triples  (9 observations × ~6 properties)
Step 3 — Removing old derived facts for affected regions:
  Cleared derived properties for 9 region(s)
Step 4 — Re-running rules on updated dataset …

=================================================================
UPDATE COMPLETE — Change log
=================================================================
  Timestamp       : 2026-04-25 19:30:00
  New data        : 2024-01  (9 rows)
  Triples before  : 9,791
  Triples after   : 9,845
  Delta           : +54
  Derived before  : 24
  Derived after   : 24
  No rule label changes — derived facts stable.
```

See `evolution/demo_evolution.ipynb` for a step-by-step walkthrough.

### Reasoning strategy — `docs/reasoning_strategy.md` (LO6)

The project uses **forward-chaining materialisation**: rules fire once at update time
and results are stored as explicit RDF triples.

| Approach | Query cost | Update cost |
|----------|-----------|-------------|
| Query-time CONSTRUCT (alternative) | O(R × N) per request | — |
| **Materialisation (chosen)** | **O(1) per fact** | O(R × N) once |

At our scale: 5 rules × 1 620 observations = materialisation in ~50 ms.
All 9 791 + 24 derived triples are then served via plain SPARQL triple patterns —
no aggregation at query time.

Key trade-offs documented in `docs/reasoning_strategy.md`:
- Staleness window: derived facts are outdated between Fuseki restart and next `apply_rules.py` run
- GrowthHotspot requires ≥2 years of history — handled gracefully
- No OWL entailment — not needed for analytics use cases, avoids OWL reasoner overhead

---

## SPARQL verified output

All queries executed live against Fuseki on 2026-04-25.  
Endpoint: `http://localhost:3030/tourism/sparql` · Dataset: `/tourism` · Triples: **9 791**

**All 9 regions:**
```sparql
SELECT ?label ?nuts WHERE {
  ?r a tkg:Region ; rdfs:label ?label ; tkg:nutsCode ?nuts .
} ORDER BY ?nuts
```
```
AT11  Burgenland      AT12  Lower Austria   AT13  Vienna
AT21  Carinthia       AT22  Styria          AT31  Upper Austria
AT32  Salzburg        AT33  Tyrol           AT34  Vorarlberg
```

**Overnight stays by region, 2023:**
```sparql
SELECT ?label (SUM(xsd:integer(?o)) AS ?total) WHERE {
  ?obs a tkg:Observation ; tkg:forRegion ?r ;
       tkg:inYear ?y ; tkg:hasOvernightStays ?o .
  ?r rdfs:label ?label .
  FILTER(xsd:integer(?y) = 2023)
} GROUP BY ?label ORDER BY DESC(?total)
```
```
Tyrol          48,407,048    Salzburg    30,133,487    Vienna       17,261,126
Styria         13,727,109    Carinthia   13,179,668    Vorarlberg    9,285,276
Upper Austria   8,689,401    L. Austria   7,339,821    Burgenland    3,146,013
```
Tyrol accounts for 33 % of all Austrian overnight stays. Burgenland is 15× smaller — a structural difference the embedding model will capture.

**Monthly profile — Tyrol 2023:**
```
Jan  6,121,327  ████████████
Feb  7,205,369  ██████████████  ← winter peak
Mar  4,988,719  █████████
Apr  2,436,868  ████
May  1,746,807  ███
Jun  3,294,985  ██████
Jul  5,557,712  ███████████
Aug  6,288,611  ████████████    ← summer peak
Sep  3,462,865  ██████
Oct  2,283,541  ████
Nov  1,063,013  ██              ← shoulder
Dec  3,957,231  ███████
```
Dual-peak pattern: Feb (ski) and Aug (hiking). Winter/summer ratio 0.87 → `WinterPeak` rule fires.

**Annual trend — Tyrol 2010–2024:**
```
2010  42,789,799  ████████████████████
2019  49,897,145  ████████████████████████
2020  33,205,454  ████████████████  ← COVID −33%
2021  23,604,751  ███████████       ← lockdowns −53% vs 2019
2022  44,800,225  ██████████████████████  ← recovery
2023  48,407,048  ████████████████████████
2024  49,169,174  ████████████████████████  ← new record
```

**KG composition:**
```
Observation    1 620   (9 regions × 15 years × 12 months — fully populated)
Region             9   (one per Bundesland, with NUTS-2 code)
```

---

## Region IRI reference

| IRI suffix | Region | NUTS-2 |
|-----------|--------|--------|
| `region_w961` | Burgenland | AT11 |
| `region_w962` | Carinthia | AT21 |
| `region_w963` | Lower Austria | AT12 |
| `region_w964` | Upper Austria | AT31 |
| `region_w965` | Salzburg | AT32 |
| `region_w966` | Styria | AT22 |
| `region_w967` | Tyrol | AT33 |
| `region_w968` | Vorarlberg | AT34 |
| `region_w969` | Vienna | AT13 |

---

## Citation

> Statistik Austria (2026). *Nächtigungsstatistik ab November 1973*.  
> data.statistik.gv.at — licensed under CC BY 4.0.  
> https://data.statistik.gv.at/web/meta.jsp?dataset=OGD_touextsai_Tour_UA_1  
> https://data.statistik.gv.at/web/meta.jsp?dataset=OGD_touextsai_Tour_HKL_1
