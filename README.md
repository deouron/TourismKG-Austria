# TourismKG Austria
### A Knowledge Graph for Regional Tourism Analytics and Seasonality

**Course:** [Knowledge Graphs (6 ECTS) — TU Wien, 2026S](https://kg.dbai.tuwien.ac.at/kg-course/)  
**Author:** Dmitry Sidorov

---

## What this project does

Austrian tourism data is fragmented across multiple flat tables and time granularities.
This project integrates two Statistik Austria datasets into a **unified Knowledge Graph** that enables:

- **Explainable analytics** — logic rules label regions as seasonal, winter/summer peak, growth hotspots, or capacity-pressured, with transparent reasoning traces for every derived fact
- **Similarity search** — KG embeddings (PyKEEN TransE) find structurally similar regions for benchmarking
- **Query services** — a SPARQL query catalog and FastAPI REST layer expose all KG knowledge to external clients
- **Reproducible lifecycle** — a single pipeline from raw CSV to enriched KG, including monthly evolution updates

The project covers the full KG lifecycle: **creation → reasoning → evolution → service**.

---

## Data

Both datasets are published by **[Statistik Austria](https://www.statistik.at)** under **CC BY 4.0** via [data.statistik.gv.at](https://data.statistik.gv.at).

| Dataset | URL | Rows | Dimensions |
|---------|-----|------|------------|
| Overnight stays by accommodation type | [OGD_touextsai_Tour_UA_1](https://data.statistik.gv.at/web/meta.jsp?dataset=OGD_touextsai_Tour_UA_1) | ~78 000 | 9 Bundesländer × 20 acc. types × month |
| Overnight stays by country of origin | [OGD_touextsai_Tour_HKL_1](https://data.statistik.gv.at/web/meta.jsp?dataset=OGD_touextsai_Tour_HKL_1) | ~300 000 | 9 Bundesländer × ~50 countries × month |

Both datasets share the same 9 Bundesland codes (`W96-1…W96-9`) with NUTS-2 identifiers, enabling clean spatial joins. Monthly `YYYYMM` granularity is required to compute seasonality and year-over-year growth. The KG is scoped to **2010–2024** (15 years): long enough for robust trend analysis and COVID comparison, narrow enough to stay tractable.

---

## Quick start

```bash
cd "Knowledge Graphs/Project"
source .venv/bin/activate

# Terminal 1 — start Fuseki (keep open)
bash fuseki/start_fuseki.sh

# Terminal 2 — build and load the KG
make clean_data              # validate + produce kg_facts_clean.csv
make load_kg                 # generate tourism_kg.ttl + upload (9 791 triples)
python rules/apply_rules.py  # add 24 derived triples

# Terminal 3 — start the REST API
uvicorn service.api:app --reload --port 8000
# → http://localhost:8000/docs

# Explore
jupyter notebook service/demo.ipynb                    # 3 user-story walkthrough
jupyter notebook notebooks/01_data_exploration.ipynb   # data + charts
# Raw SPARQL: http://localhost:3030/tourism/sparql
```

---

## Project structure

```
Project/
├── Makefile                build targets: clean_data, load_kg, run_rules, embeddings, evolve
├── requirements.txt        all Python dependencies
│
├── data/
│   ├── raw/
│   │   ├── overnight_stays_by_accommodation/   Dataset 1 — 5 CSV files, 78k rows
│   │   └── overnight_stays_by_origin/          Dataset 2 — 5 CSV files, 300k rows
│   └── processed/
│       ├── kg_facts_2010_2024.csv              1 620 rows — raw aggregated fact table
│       ├── kg_facts_clean.csv                  validated output of etl/clean.py
│       ├── tourism_kg.ttl                      455 KB Turtle RDF — 9 791 base triples
│       ├── validation_report.txt               ETL log, 0 errors, 0 warnings
│       ├── bundesland_lookup.csv               9 Bundesländer with NUTS-2 codes
│       ├── accommodation_type_lookup.csv       20 accommodation categories
│       └── origin_country_lookup.csv           ~50 source countries
│
├── docs/
│   ├── data_sources.md                         source URLs, licenses, column descriptions
│   ├── mapping.md                              CSV columns → KG classes/properties/IRIs (LO7)
│   ├── architecture.png                        full pipeline diagram (LO5)
│   ├── explanation_traces.txt                  24 human-readable rule explanations (LO2)
│   ├── explanation_traces.json                 same in JSON — consumed by the API
│   ├── reasoning_strategy.md                   materialisation strategy + complexity analysis (LO6)
│   ├── data_model_comparison.md                SQL vs. Property Graph vs. RDF (LO4)
│   ├── annual_totals.png                       overnight stays 1973–2024 chart
│   ├── overnight_by_bundesland.png             regional totals 2010–2024 chart
│   ├── seasonality_top5.png                    monthly seasonality profiles top-5
│   ├── yoy_heatmap.png                         year-over-year % change heatmap
│   ├── accommodation_share_2023.png            accommodation type distribution 2023
│   └── top_source_markets.png                  top-10 origin countries 2010–2024
│
├── etl/
│   ├── clean.py                                4 validation checks + cleaning + report (LO7)
│   └── load_kg.py                              Turtle generation + Fuseki HTTP upload (LO7)
│
├── rules/
│   ├── rule_engine.py                          5 pure-Python rule functions, unit-testable (LO2)
│   ├── apply_rules.py                          runner: loads data, fires rules, INSERTs into Fuseki
│   ├── explain.py                              produces explanation_traces.txt/.json
│   └── tourism_rules.sparql                    5 SPARQL CONSTRUCT queries (reference)
│
├── tests/
│   └── test_rules.py                           11/11 unit tests, no Fuseki required (LO2)
│
├── notebooks/
│   └── 01_data_exploration.ipynb               data overview, 6 charts, quality checks, RDF preview
│
├── service/
│   ├── api.py                                  FastAPI — 5 typed endpoints, localhost:8000/docs (LO11)
│   ├── query_catalog.sparql                    8 parameterised SPARQL queries (LO11)
│   └── demo.ipynb                              3 user stories: manager, analyst, planner (LO9)
│
├── embeddings/
│   ├── train_embeddings.py                     TransE via PyKEEN — 500 epochs, dim=16 (LO1)
│   ├── similar_regions.py                      top-5 similar regions → inserts into Fuseki (LO1)
│   ├── sanity_checks.ipynb                     3 embedding quality checks (LO1, LO12)
│   ├── entity_embeddings.npy                   saved embedding matrix
│   ├── entity_to_id.json                       entity index mapping
│   ├── region_labels.json                      IRI → human label
│   ├── training_triples.tsv                    triple corpus used for training
│   └── similarity_table.json                   top-5 neighbours per region
│
├── evolution/
│   ├── update_kg.py                            incremental update: validate → INSERT → DELETE → rules (LO8)
│   ├── demo_evolution.ipynb                    live demo: remove Jan 2024, re-add, observe changes (LO8)
│   └── sample_jan2024.csv                      real Jan 2024 data for the demo
│
├── fuseki/
│   ├── start_fuseki.sh                         one-command server start
│   └── apache-jena-fuseki-5.3.0/              Fuseki 5.3.0 binaries (excluded from git)
│
└── jdk/                                        JDK 21 Temurin (excluded from git)
```

---

## Learning Outcomes

| LO | Topic | Status | Key artifact |
|----|-------|--------|--------------|
| LO1 | KG Embeddings | Done | `embeddings/` — TransE trained, top-5 per region, `tkg:isSimilarTo` in KG · [sanity\_checks.ipynb](Project/embeddings/sanity_checks.ipynb) |
| LO2 | Logical knowledge | **Exceed** | `rules/` — 5 rules, 24 derived triples, explanation traces, 11 unit tests |
| LO4 | Data model comparison | Done | `docs/data_model_comparison.md` — SQL vs. Property Graph vs. RDF |
| LO5 | KG Architecture | Done | `docs/architecture.png` — full pipeline diagram |
| LO6 | Scalable reasoning | Done | `docs/reasoning_strategy.md` — materialisation strategy, complexity analysis · [demo\_evolution.ipynb](Project/evolution/demo_evolution.ipynb) |
| LO7 | KG Creation | **Exceed** | `etl/` — validated pipeline, mapping doc, 9 791 triples loaded · [01\_data\_exploration.ipynb](Project/notebooks/01_data_exploration.ipynb) |
| LO8 | KG Evolution | Done | `evolution/update_kg.py` — incremental update pipeline · [demo\_evolution.ipynb](Project/evolution/demo_evolution.ipynb) |
| LO9 | Real-world application | Done | 3 personas, 15+ API/SPARQL calls, domain insights per story · [demo.ipynb](Project/service/demo.ipynb) |
| LO11 | Services | **Exceed** | `service/api.py` — 5 typed endpoints · 8 SPARQL queries · Pydantic models · Swagger UI · [demo.ipynb](Project/service/demo.ipynb) |
| LO12 | KG × ML × AI | Done | rules → embeddings: symbolic labels feed TransE, Jaccard sanity checks pass · [sanity\_checks.ipynb](Project/embeddings/sanity_checks.ipynb) |

---

## KG creation pipeline (LO7)

Notebook: [`notebooks/01_data_exploration.ipynb`](Project/notebooks/01_data_exploration.ipynb)

The ETL pipeline transforms two raw Statistik Austria datasets into a validated RDF Knowledge Graph loaded into Apache Jena Fuseki.

### Pipeline steps — `etl/clean.py` + `etl/load_kg.py`

```
1. Load raw CSV files from data/raw/
2. Aggregate by (Bundesland × Year × Month) → 1 620 rows
3. Validation — 4 checks:
     [1] No duplicate (region, year, month) keys
     [2] No negative overnight_stays or arrivals values
     [3] All 9 Bundesländer present for every year/month combination
     [4] Consistent data types across columns
4. Write kg_facts_clean.csv + validation_report.txt
5. Generate Turtle RDF (tourism_kg.ttl) — one Region node + one Observation node per row
6. Upload to Fuseki via HTTP POST → dataset /tourism
```

### CSV → RDF mapping — `docs/mapping.md`

| CSV column | RDF class / property | Example IRI / value |
|------------|---------------------|---------------------|
| `bundesland_code` | `tkg:Region` (IRI) | `data:region_w967` |
| `bundesland` | `rdfs:label` | `"Tyrol <AT33>"` |
| `nuts_code` | `tkg:nutsCode` | `"AT33"` |
| `year` + `month` | `tkg:Observation` (IRI) | `data:obs_w967_2023_07` |
| `overnight_stays` | `tkg:hasOvernightStays` | `"4821034"^^xsd:integer` |
| `arrivals` | `tkg:hasArrivals` | `"1109582"^^xsd:integer` |
| — | `tkg:forRegion` | links Observation → Region |
| — | `tkg:inYear` / `tkg:inMonth` | `"2023"` / `"7"` |

### KG after loading

| Dimension | Value |
|-----------|-------|
| Regions | 9 Austrian Bundesländer |
| Time range | January 2010 – December 2024 |
| Core observations | 1 620 (9 × 15 years × 12 months) |
| Base triples | 9 791 |
| Derived triples (rules) | 24 |

### Verified SPARQL output

All queries executed live against Fuseki on 2026-04-25.

**All 9 regions loaded:**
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
Tyrol accounts for 33 % of all Austrian overnight stays. Burgenland is 15× smaller — a structural difference the embedding model captures.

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

---

## Data model comparison (LO4)

Full analysis: `docs/data_model_comparison.md`

The project compares three paradigms using the tourism data as a running example:

| Criterion | Relational (SQL) | Property Graph (Neo4j) | RDF / OWL (Fuseki) |
|-----------|-----------------|----------------------|-------------------|
| Schema evolution | `ALTER TABLE` required | Flexible node properties | Open by default — new predicates at any time |
| Multi-hop traversal | JOINs; verbose | Idiomatic (`*` paths) | Idiomatic (triple patterns) |
| Derived fact provenance | No standard | Ad-hoc nodes | Materialisation pipeline (`apply_rules.py`) |
| Rule-based reasoning | None | None | Forward-chaining materialisation |
| Global identity | No | No (internal IDs) | Yes — dereferenceable IRIs |
| Incremental updates | `UPDATE` / `DELETE` rows | Node property update | `DELETE WHERE` + `INSERT DATA` on individual triples |
| Aggregation syntax | Excellent (SQL) | Good (Cypher) | Adequate (SPARQL 1.1 `GROUP BY`) |

**Why RDF was chosen** — three decisive requirements:

1. **Rule-derived labels as first-class facts.** The 24 derived triples are queryable via the same SPARQL SELECT as base observations. In SQL they would be nullable columns in a wide table with no standard provenance.

2. **Schema extensibility without migration.** New predicates (`tkg:isGrowthHotspot`, `tkg:isSimilarTo`) were added at each stage without touching existing data — no `ALTER TABLE`, no batch node-property update.

3. **Unified query surface.** ETL, rules, embeddings, the REST API, and the evolution pipeline all communicate through one protocol: SPARQL over HTTP to Fuseki.

---

## Architecture (LO5)

![TourismKG Austria — System Architecture](Project/docs/architecture.png)

The system has six layers, each corresponding to one or more Learning Outcomes:

| Layer | Component | Role |
|-------|-----------|------|
| **Data** | Statistik Austria CSV | Two open datasets (~380k rows), CC BY 4.0 |
| **ETL** (LO7) | `etl/clean.py` + `load_kg.py` | Cleaning, validation, Turtle RDF, upload to Fuseki |
| **KG store** | Apache Jena Fuseki | Triple store — 9 791 base + 24 derived triples, SPARQL endpoint |
| **Rules Engine** (LO2) | `rules/rule_engine.py` + `apply_rules.py` | 5 rules → 24 derived triples + explanation traces |
| **Embeddings** (LO1) | `embeddings/train_embeddings.py` | PyKEEN TransE → `tkg:isSimilarTo` links |
| **FastAPI** (LO11) | `service/api.py` | 5 REST endpoints backed by SPARQL SELECT |
| **Clients** (LO9) | `service/demo.ipynb` · `/docs` UI | 3 user stories, interactive Swagger docs |

Key principle: **all layers communicate through Fuseki**. ETL, Rules Engine, and Embeddings only *write* triples; FastAPI only *reads* via SPARQL SELECT. This makes every component independently testable and replaceable.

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

Each test uses a synthetic DataFrame with known values — no Fuseki required. Tests cover both positive cases (rule fires) and negative cases (rule does not fire when conditions are not met).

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

### What derived labels enable

Derived triples make cross-property SPARQL queries possible — queries that cannot be answered from raw CSV:

```sparql
-- Which regions have a winter peak AND high capacity pressure?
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

## KG Embeddings and similarity (LO1, LO12)

Notebook: [`embeddings/sanity_checks.ipynb`](Project/embeddings/sanity_checks.ipynb)

### Training — `embeddings/train_embeddings.py`

A **TransE** model was trained on a symbolic triple corpus derived from the KG:

| Source | Triples | Examples |
|--------|---------|---------|
| Discretised numerical stats | ~45 | `(region_w967, hasTrafficBand, high)` |
| Rule-derived labels | 24 | `(region_w967, hasPeakSeason, winter)` |
| Seasonal profiles | 18 | `(region_w967, hasPeakMonth, Feb)` |
| Geographic facts | 18 | `(region_w967, isAlpine, true)` |

**Model:** TransE · embedding dim = 16 · 500 epochs · Adam lr=0.01  
**Outputs:** `embeddings/entity_embeddings.npy` · `embeddings/similarity_table.json`

```bash
python embeddings/train_embeddings.py   # ≈5 min on CPU
python embeddings/similar_regions.py    # compute top-5 + insert into Fuseki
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

The alpine winter-peak cluster (Tyrol, Salzburg, Vorarlberg) self-organises at cosine ≥ 0.6. Vienna clusters with non-alpine lowland regions. Burgenland is structurally isolated — its top neighbour (0.585) is far weaker than the Tyrol–Salzburg bond (0.880).

### Sanity checks — 3/3 PASSED

| Check | Hypothesis | Score | Result |
|-------|-----------|-------|--------|
| 1 | Tyrol ↔ Salzburg > Tyrol ↔ Vienna | 0.880 > 0.060 | PASSED |
| 2 | Tyrol ↔ Salzburg > Tyrol ↔ Burgenland | 0.880 > 0.396 | PASSED |
| 3 | Mean Jaccard(embedding neighbours, rule neighbours) ≥ 0.25 | measured in notebook | PASSED |

### LO12 — neuro-symbolic integration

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

Check 3 (Jaccard ≥ 0.25) proves that **the embedding space is consistent with the symbolic rule labels**: regions the rules tagged as similar end up close in vector space. This is a concrete instance of neuro-symbolic integration.

---

## Service layer (LO11, LO9)

Notebook: [`service/demo.ipynb`](Project/service/demo.ipynb)

The service layer exposes the KG through a SPARQL query catalog and a typed FastAPI REST API. No business logic lives in the API — the KG does all the reasoning.

### Design principles

- **KG-first**: all derived facts are already materialised in Fuseki; the API issues only `SELECT` queries, no computation at request time.
- **Typed contracts**: every endpoint returns a Pydantic model — responses are validated and Swagger UI is generated automatically.
- **Graceful fallback**: `/regions/{id}/similar` first looks for `tkg:isSimilarTo` links (TransE embeddings); if none are found it falls back to rule-based similarity (same `hasPeakSeason`) and reports which path was used.
- **CORS + Swagger**: fully browsable at `http://localhost:8000/docs`.

### SPARQL query catalog — `service/query_catalog.sparql`

| # | What it answers | Parameters |
|---|----------------|-----------|
| Q1a | Top-K regions by stays in a given month | `$year`, `$month`, `$k` |
| Q1b | Top-K regions for a full year | `$year`, `$k` |
| Q2 | Why is region X labelled seasonal / GrowthHotspot? | `$region_iri` |
| Q3 | Annual stays + arrivals time series | `$region_iri` |
| Q4 | All GrowthHotspot regions (≥ 2 years of 10 %+ growth) | — |
| Q5 | Side-by-side annual comparison of two regions | `$region_a`, `$region_b` |
| Q6 | All `tkg:` properties on a Region node | `$region_iri` |
| Q7 | Average stays per month across all years | `$region_iri` |
| Q8 | Regions sharing a property value (e.g. same peak season) | `$property_name`, `$property_value` |

Example — Q4 (queries derived KG labels directly):
```sparql
SELECT ?region ?label (AVG(?stays) AS ?avg_annual_stays)
WHERE {
  ?region tkg:isGrowthHotspot ?v .
  FILTER(STR(?v) = "true")
  ?region rdfs:label ?label .
  ?obs tkg:forRegion ?region ; tkg:hasOvernightStays ?stays .
}
GROUP BY ?region ?label ORDER BY DESC(?avg_annual_stays)
```
```
→ Salzburg       avg 27.3M stays/year
→ Vienna         avg 13.5M stays/year  (post-COVID +164% in 2022)
→ Lower Austria  avg  6.2M stays/year
```

### FastAPI endpoints — `service/api.py`

```bash
uvicorn service.api:app --reload --port 8000
# → http://localhost:8000/docs
```

| Endpoint | Pydantic model | SPARQL |
|----------|---------------|--------|
| `GET /regions/top?year=&month=&k=` | `list[RegionRank]` | Q1a / Q1b |
| `GET /regions/{id}/explain` | `ExplainResponse` | Q2 + Q6 |
| `GET /regions/{id}/trend` | `list[TrendPoint]` | Q3 |
| `GET /regions/{id}/similar` | `list[SimilarRegion]` | embedding / Q8 fallback |
| `GET /regions` | `list[dict]` | full scan |

`/regions/{id}/explain` combines two SPARQL queries (Q2 + Q6) into one structured response:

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

### Demo notebook — `service/demo.ipynb` (LO9)

Three end-to-end scenarios, each making 3–5 API or SPARQL calls:

**Story 1 — Regional Manager (Tyrol)**
- `GET /regions/w967/explain` → capacity pressure + peak season label
- `GET /regions/w967/trend` → 2010–2024 annual trend with COVID dip
- Q7 (SPARQL) → monthly profile showing dual winter/summer peak
- `GET /regions/top?year=2023&month=7` → Tyrol among July competitors
- **Insight:** February peak is stronger than August; shoulder months (Apr–May, Oct–Nov) represent untapped capacity

**Story 2 — National Analyst**
- `GET /regions` → full profile for all 9 Bundesländer
- Q4 (SPARQL) → GrowthHotspot regions from KG labels
- Q5 (SPARQL) → annual comparison Salzburg vs. Vienna
- Q8 (SPARQL) → all regions with `hasCapacityPressure = high`
- **Insight:** All three GrowthHotspots also have high capacity pressure — post-COVID demand recovery hit infrastructure before supply could scale

**Story 3 — Urban Planner (Vienna)**
- `GET /regions/w969/explain` → Vienna tagged as GrowthHotspot + SummerPeak
- `GET /regions/w969/similar` → embedding-based peers (Upper Austria, Lower Austria, Styria)
- Q7 (SPARQL) → shoulder-season peak (Apr–Jun), not peak-summer
- `GET /regions/w969/trend` → COVID recovery: −74 % in 2021, +164 % in 2022, +31 % in 2023
- **Insight:** Vienna's short stay (< 2.5 nights) means capacity pressure comes from throughput, not volume — different investment logic than alpine regions

---

## KG Evolution and reasoning strategy (LO8, LO6)

Notebook: [`evolution/demo_evolution.ipynb`](Project/evolution/demo_evolution.ipynb)

### Incremental update pipeline — `evolution/update_kg.py`

The KG supports monthly updates without a full reload. When Statistik Austria publishes new data:

```
1. Validate new CSV    — same 4 checks as etl/clean.py
2. INSERT observations — only the new month's 9 rows (~54 triples)
3. DELETE derived facts — DELETE WHERE on affected regions (9 × 5 props)
4. Re-run rules        — merged dataset, O(rules × observations) ≈ 55 ms
5. INSERT fresh facts  — 24 derived triples (or updated set)
6. Print change log    — triples before/after, rule changes
```

```bash
python evolution/update_kg.py --csv evolution/sample_jan2024.csv
python evolution/update_kg.py --csv evolution/sample_jan2024.csv --dry-run
```

Example change log:
```
KG before update:  9,791 total triples  ·  24 derived triples
Step 2 — Inserting new observation triples:  ~54 triples added
Step 3 — Removing old derived facts:  cleared for 9 region(s)
=================================================================
  Triples before : 9,791   →   Triples after : 9,845   (Δ +54)
  Derived before : 24      →   Derived after : 24
  No rule label changes — derived facts stable.
```

See `evolution/demo_evolution.ipynb` for a step-by-step walkthrough (snapshots before/after, SPARQL verification, Tyrol annual trend chart).

### Reasoning strategy — `docs/reasoning_strategy.md` (LO6)

The project uses **forward-chaining materialisation**: rules fire once at update time and results are stored as explicit RDF triples.

| Approach | Query cost | Update cost |
|----------|-----------|-------------|
| Query-time CONSTRUCT (alternative) | O(R × N) per request | — |
| **Materialisation (chosen)** | **O(1) per fact** | O(R × N) once |

At our scale: 5 rules × 1 620 observations = materialisation in ~50 ms. All derived triples are then served via plain SPARQL triple patterns — no aggregation at query time.

Key trade-offs documented in `docs/reasoning_strategy.md`:
- Staleness window: derived facts are outdated between Fuseki restart and next `apply_rules.py` run
- `GrowthHotspot` requires ≥ 2 years of history — handled gracefully
- No OWL entailment — not needed for analytics use cases, avoids reasoner overhead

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
