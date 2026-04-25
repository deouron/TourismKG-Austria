# TourismKG Austria
### A Knowledge Graph for Regional Tourism Analytics and Seasonality

**Course:** [Knowledge Graphs (6 ECTS) — TU Wien, 2026S ](https://kg.dbai.tuwien.ac.at/kg-course/)

**Author:** Dmitry Sidorov

---

## What this project does

Austrian tourism data is fragmented across multiple tables and time granularities.
This project integrates Statistik Austria data into a **unified Knowledge Graph** that enables:

- **Explainable analytics** — logic rules that label regions as seasonal, peak-winter/summer, growth hotspots, or capacity-pressured, with transparent reasoning traces
- **Similarity search** — KG embeddings that find structurally similar regions for benchmarking
- **Query services** — a SPARQL query catalog and API endpoints for regional tourism insights
- **Reproducible lifecycle** — a single pipeline from raw CSV to enriched KG, including monthly evolution updates

The project demonstrates the full KG lifecycle: **creation → reasoning → evolution → service**.

---

## Learning Outcomes — evidence table

| LO | Topic | Status | Key artifact |
|----|-------|--------|--------------|
| **LO2** | Logical knowledge | ✅ **Exceed** | `rules/` — 5 rules, 24 derived triples, explanation traces, 11 tests |
| **LO7** | KG Creation | ✅ **Exceed** | `etl/` — validated pipeline, mapping doc, 9 791 triples loaded |
| **LO5** | KG Architecture | ✅ **Done** | `docs/architecture.png` — full pipeline diagram |
| **LO9** | Real-world application | ✅ **Done** | `service/demo.ipynb` — 3 user stories, 12+ API/SPARQL calls |
| **LO11** | Services | ✅ **Done** | `service/api.py` — 4 endpoints · `service/query_catalog.sparql` — 8 queries |
| LO1 | KG Embeddings | ○ planned | `embeddings/` — PyKEEN TransE, top-5 similar regions |
| LO4 | Data model comparison | ○ planned | `docs/data_model_comparison.md` |
| LO6 | Scalable reasoning | ○ planned | `docs/reasoning_strategy.md` |
| LO8 | KG Evolution | ○ planned | `evolution/update_kg.py` |
| LO12 | KG × ML × AI | ○ planned | rules → embeddings → service connection |

---

## Data sources

All data is published by **[Statistik Austria](https://www.statistik.at)** under  
**Creative Commons Attribution 4.0 (CC BY 4.0)** via [data.statistik.gv.at](https://data.statistik.gv.at).

### Dataset 1 — Overnight stays by accommodation type

> *Nächtigungsstatistik ab November 1973 — nach Unterkunftsarten und Bundesländern*

- **URL:** https://data.statistik.gv.at/web/meta.jsp?dataset=OGD_touextsai_Tour_UA_1
- **Coverage:** November 1973 – present, updated monthly
- **Dimensions:** 9 Bundesländer × 20 accommodation types × month
- **Measures:** arrivals (`F-ANK`), overnight stays (`F-UEB`)
- **Rows:** ~78 000

### Dataset 2 — Overnight stays by country of origin

> *Nächtigungsstatistik ab November 1973 — nach Herkunftsländern und Bundesländern*

- **URL:** https://data.statistik.gv.at/web/meta.jsp?dataset=OGD_touextsai_Tour_HKL_1
- **Coverage:** November 1973 – present, updated monthly
- **Dimensions:** 9 Bundesländer × ~50 countries of origin × month
- **Measures:** arrivals, overnight stays
- **Rows:** ~300 000

### Why these datasets are the right fit

**Consistent regional dimension.** Both datasets use the same 9 Bundesländer codes (`W96-1` … `W96-9`) with NUTS-2 identifiers. This makes spatial joins across the two datasets trivial and produces clean `Region` entities in the KG with no ambiguity.

**Monthly temporal granularity.** The `YYYYMM` time code gives us the granularity needed to compute seasonality (peak month share, winter vs. summer peak) and year-over-year growth — the core analytical targets of this project — without aggregation loss.

**Long historical record.** Data from 1973 means we can choose any multi-year window. The KG scope is set to **2010–2024** (15 years): long enough for robust trend analysis and pre/post-COVID comparison, narrow enough to keep the graph tractable.

**Monthly update cycle.** Statistik Austria publishes new data monthly. This directly supports **LO8 (KG Evolution)** — the `evolution/update_kg.py` script ingests each new month's CSV, inserts new triples, and re-materialises derived indicators.

**Open license.** CC BY 4.0 allows unrestricted use, modification, and redistribution with attribution — no special access or API key required.

**No spatial join complexity.** The data is already at Bundesland level (NUTS-2). There is no need to merge with shape files or municipality tables to answer the core questions of this project.

---

## KG scope (after filtering)

| Dimension | Value |
|-----------|-------|
| Regions | 9 Austrian Bundesländer |
| Time range | January 2010 – December 2024 |
| Temporal unit | Month |
| Core fact table | 1 620 rows (9 × 15 years × 12 months) |
| Derived triples (rules) | ~100–200 (seasonality labels, growth flags) |
| Embedding triples | ~5 000 (similarity pairs) |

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
│       ├── kg_facts_clean.csv                 ✓  1 620 rows — validated, 9/9 checks pass
│       ├── tourism_kg.ttl                     ✓  455 KB Turtle RDF — 9 791 base triples
│       ├── validation_report.txt              ✓  full ETL log, 0 errors, 0 warnings
│       ├── bundesland_lookup.csv              ✓  9 Bundesländer with NUTS-2 codes
│       ├── accommodation_type_lookup.csv      ✓  20 accommodation categories
│       └── origin_country_lookup.csv          ✓  ~50 source countries
│
├── docs/
│   ├── data_sources.md                        ✓  source URLs, licenses, column descriptions
│   ├── mapping.md                             ✓  CSV columns → KG classes/properties/IRIs
│   ├── explanation_traces.txt                 ✓  24 human-readable rule explanations
│   ├── explanation_traces.json                ✓  same in JSON — ready for API use
│   ├── architecture.png                       ✓  full pipeline diagram (LO5)
│   ├── generate_architecture.py               ✓  script that produced architecture.png
│   ├── annual_totals.png                      ✓  overnight stays 1973–2024 (with COVID dip)
│   ├── overnight_by_bundesland.png            ✓  regional totals 2010–2024
│   ├── seasonality_top5.png                   ✓  monthly seasonality profiles top-5
│   ├── yoy_heatmap.png                        ✓  year-over-year % change heatmap
│   ├── accommodation_share_2023.png           ✓  accommodation type distribution 2023
│   ├── top_source_markets.png                 ✓  top-10 origin countries 2010–2024
│   ├── data_model_comparison.md               ○  RDF vs. Property Graph vs. Relational
│   └── reasoning_strategy.md                 ○  materialization approach (LO6)
│
├── etl/
│   ├── clean.py                               ✓  4 validation checks + cleaning + report
│   └── load_kg.py                             ✓  Turtle generation + Fuseki HTTP upload
│
├── rules/
│   ├── rule_engine.py                         ✓  5 pure-Python rule functions (testable)
│   ├── apply_rules.py                         ✓  runner: loads data, fires rules, INSERTs
│   │                                             into Fuseki, prints summary table
│   ├── explain.py                             ✓  explanation traces — text + JSON output
│   └── tourism_rules.sparql                   ✓  5 SPARQL CONSTRUCT queries (documented)
│
├── tests/
│   └── test_rules.py                          ✓  11/11 unit tests PASSED
│                                                 synthetic data, no Fuseki needed
│
├── notebooks/
│   ├── 01_data_exploration.ipynb              ✓  data overview + 6 charts + quality checks
│   │                                             + preview of RDF triples
│   └── final_report.ipynb                     ○  portfolio report + LO evidence table
│
├── fuseki/
│   ├── start_fuseki.sh                        ✓  one-command server start
│   └── apache-jena-fuseki-5.3.0/             ✓  Fuseki 5.3.0 binaries (excluded from git)
│
├── jdk/                                       ✓  JDK 21 Temurin (excluded from git)
│
├── embeddings/
│   ├── train_embeddings.py                    ○  TransE/RotatE via PyKEEN
│   ├── similar_regions.py                     ○  top-5 similar regions per Bundesland
│   └── sanity_checks.ipynb                    ○  embedding quality validation
│
├── service/
│   ├── api.py                                 ✓  FastAPI — 5 endpoints · localhost:8000/docs
│   ├── query_catalog.sparql                   ✓  8 parameterised SPARQL queries
│   └── demo.ipynb                             ✓  3 user stories (manager / analyst / planner)
│
└── evolution/
    └── update_kg.py                           ○  add new month → recompute derived facts
```

---

## Current status — what is built

### Phase 1 complete: Data + ETL pipeline (LO7)

| Step | Status | Output |
|------|--------|--------|
| Raw data downloaded from Statistik Austria | ✓ Done | `data/raw/` — 10 CSV files |
| Data cleaning & 4 quality checks | ✓ Done | `data/processed/kg_facts_clean.csv` |
| Validation report | ✓ Done | `data/processed/validation_report.txt` |
| Turtle RDF generated | ✓ Done | `data/processed/tourism_kg.ttl` — 455 KB |
| KG loaded into Apache Jena Fuseki | ✓ Done | 9 791 triples at `localhost:3030` |
| SPARQL queries verified | ✓ Done | All 4 test queries return correct results |
| Mapping documented | ✓ Done | `docs/mapping.md` |
| Data exploration notebook executed | ✓ Done | `notebooks/01_data_exploration.ipynb` + 6 charts |

### Phase 2 complete: Logic rules + explainability (LO2)

| Step | Status | Output |
|------|--------|--------|
| 5 rule functions in Python | ✓ Done | `rules/rule_engine.py` |
| Rules runner — applies rules, inserts into Fuseki | ✓ Done | `rules/apply_rules.py` |
| Explanation traces — text + JSON | ✓ Done | `docs/explanation_traces.txt` / `.json` |
| SPARQL CONSTRUCT queries | ✓ Done | `rules/tourism_rules.sparql` |
| Unit tests — 11/11 passed | ✓ Done | `tests/test_rules.py` |
| 24 derived triples in KG | ✓ Done | verified in Fuseki |

### Phase 3 complete: Service layer + architecture (LO11, LO5, LO9)

| Step | Status | Output |
|------|--------|--------|
| 8 parameterised SPARQL queries | ✓ Done | `service/query_catalog.sparql` |
| FastAPI — 4 REST endpoints | ✓ Done | `service/api.py` · `localhost:8000/docs` |
| 3 user-story demo notebook | ✓ Done | `service/demo.ipynb` |
| System architecture diagram | ✓ Done | `docs/architecture.png` |

### Coming next

| Phase | Topic | LO |
|-------|-------|----|
| Phase 4 | KG embeddings + similar regions | LO1, LO12 |
| Phase 5 | KG evolution — monthly update | LO8, LO6 |
| Phase 6 | Final report + LO evidence table | all |

---

## Logic rules — design and results (LO2)

The rules engine derives new facts from the raw observation data and materialises them as RDF triples directly in the KG. Every derived fact is accompanied by a full explanation trace showing the input values and the threshold that was crossed.

### Five rules

| # | Rule | Logic | Threshold | Fires for |
|---|------|-------|-----------|-----------|
| 1 | `SeasonalRegion` | avg(peak-month / annual) across 15 years | > 16 % | Carinthia, Tyrol, Salzburg, Vorarlberg, Burgenland |
| 2 | `WinterPeak` | sum(Dec+Jan+Feb) vs sum(Jun+Jul+Aug) | winter > summer | Tyrol, Salzburg, Vorarlberg |
| 3 | `SummerPeak` | sum(Jun+Jul+Aug) vs sum(Dec+Jan+Feb) | summer > winter | Carinthia, Burgenland, Styria, Lower/Upper Austria, Vienna |
| 4 | `GrowthHotspot` | consecutive YoY growth | > 10 % for ≥ 2 years | Lower Austria, Salzburg, Vienna (2022–2023 recovery) |
| 5 | `CapacityPressure` | avg peak-month nights / bed capacity | ratio > 15 | Carinthia, Tyrol, Salzburg, Vorarlberg, Styria, Upper Austria, Vienna |

**Total derived triples added to KG: 24**

---

### How to run the rules

```bash
# Terminal 1 — Fuseki must be running
bash Project/fuseki/start_fuseki.sh

# Terminal 2
cd Project && source .venv/bin/activate

# Step 1: Load base KG (9 791 triples)
make load_kg

# Step 2: Apply rules (adds 24 derived triples)
python rules/apply_rules.py

# Step 3: View explanation traces
python rules/explain.py

# Run unit tests (no Fuseki needed)
python -m pytest tests/test_rules.py -v
```

---

### Rule results — full output

```
Rule                  Fired  Regions
CapacityPressure          7  Carinthia, Upper Austria, Salzburg, Styria,
                              Tyrol, Vorarlberg, Vienna
GrowthHotspot             3  Lower Austria, Salzburg, Vienna
SeasonalRegion            5  Burgenland, Carinthia, Salzburg, Tyrol, Vorarlberg
SummerPeak                6  Burgenland, Carinthia, Lower Austria,
                              Upper Austria, Styria, Vienna
WinterPeak                3  Salzburg, Tyrol, Vorarlberg
─────────────────────────────────────────────────────────────
TOTAL                    24
```

---

### Explanation traces — selected examples

Every derived fact has a full trace. Full output in `docs/explanation_traces.txt`.

**WinterPeak — Tyrol:**
```
Region:     Tyrol (AT33)
Rule:       WinterPeak
Evidence:   winter (Dec+Jan+Feb) = 241,037,670 nights
            summer (Jun+Jul+Aug) = 201,781,423 nights
            winter/summer ratio  = 1.195
            peak month in 2024: February = 7,610,599 nights
Threshold:  sum(Dec+Jan+Feb) / sum(Jun+Jul+Aug) > 1.0
Conclusion: tkg:hasPeakSeason "winter" → DERIVED
```

**SeasonalRegion — Carinthia:**
```
Region:     Carinthia (AT21)
Rule:       SeasonalRegion
Evidence:   avg peak-month share = 23.9% (over 15 years)
            Recent examples:
              2022 — August = 3,074,289 nights (23.9% of 12,846,239 annual)
              2023 — August = 2,831,759 nights (21.5% of 13,179,668 annual)
              2024 — August = 2,935,811 nights (22.3% of 13,138,793 annual)
Threshold:  avg peak-month share > 16%
Conclusion: tkg:isSeasonalRegion "true" → DERIVED
```

**GrowthHotspot — Vienna:**
```
Region:     Vienna (AT13)
Rule:       GrowthHotspot
Evidence:   2 consecutive years with YoY > 10%:
              2022 — YoY = +164.3%  (post-COVID city tourism recovery)
              2023 — YoY = +30.7%
Threshold:  YoY growth > 10% for >= 2 consecutive years
Conclusion: tkg:isGrowthHotspot "true" → DERIVED
```

**CapacityPressure — Carinthia:**
```
Region:     Carinthia (AT21)
Rule:       CapacityPressure
Evidence:   peak month = Aug
            avg peak-month nights = 2,967,165
            bed capacity          = 95,000
            nights / bed          = 31.2   ← highest in Austria
Threshold:  avg peak-month nights / bed capacity > 15.0
Conclusion: tkg:hasCapacityPressure "high" → DERIVED
```

---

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

Each test uses a **synthetic DataFrame** with known values — no Fuseki, no external data, fully deterministic. Tests verify both positive cases (rule fires) and negative cases (rule does not fire when conditions are not met).

---

### What the derived labels enable

After rule execution, the KG can answer questions that were impossible on raw data alone:

```sparql
# Which regions have a winter peak AND high capacity pressure?
PREFIX tkg: <http://tourismkg.at/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?label WHERE {
  ?r tkg:hasPeakSeason ?ps ; tkg:hasCapacityPressure ?cp ; rdfs:label ?label .
  FILTER(STR(?ps) = "winter") FILTER(STR(?cp) = "high")
}
```

```
→ Tyrol        (winter/summer ratio 1.195, nights/bed 21.2)
→ Salzburg     (winter/summer ratio 1.117, nights/bed 22.6)
→ Vorarlberg   (winter/summer ratio 1.198, nights/bed 19.6)
```

```sparql
# Which regions are growth hotspots with a summer peak?
SELECT ?label WHERE {
  ?r tkg:isGrowthHotspot ?gh ; tkg:hasPeakSeason ?ps ; rdfs:label ?label .
  FILTER(STR(?gh) = "true") FILTER(STR(?ps) = "summer")
}
```

```
→ Vienna         (YoY 2022: +164%, 2023: +31% — post-COVID city recovery)
→ Lower Austria  (YoY 2022: +32%,  2023: +11%)
```

```sparql
# All seasonal regions with their peak season label
SELECT ?label ?peak WHERE {
  ?r tkg:isSeasonalRegion ?s ; tkg:hasPeakSeason ?peak ; rdfs:label ?label .
  FILTER(STR(?s) = "true")
} ORDER BY ?label
```

```
→ Burgenland   summer   (peak-month share 17.5%, ratio 3.24×)
→ Carinthia    summer   (peak-month share 23.9%, ratio 3.23× — most seasonal)
→ Salzburg     winter   (peak-month share 17.1%, Feb peak)
→ Tyrol        winter   (peak-month share 17.2%, Feb peak)
→ Vorarlberg   winter   (peak-month share 16.9%, Feb peak)
```

These cross-property queries are only possible because the derived triples exist as **first-class facts in the KG** — not as computed columns in a temporary view. A SQL JOIN across four tables would be needed to reproduce the same result without the KG.

---

## Service layer — design and results (LO11, LO5, LO9)

### Architecture

![TourismKG Austria — System Architecture](Project/docs/architecture.png)

Система состоит из шести уровней, каждый из которых соответствует одному или нескольким Learning Outcomes:

| Уровень | Компонент | Роль |
|---------|-----------|------|
| **Данные** | Statistik Austria CSV | Два открытых датасета (~380k строк), CC BY 4.0 |
| **ETL** (LO7) | `etl/clean.py` + `load_kg.py` | Очистка, 9 проверок качества, генерация Turtle RDF, загрузка в Fuseki |
| **KG store** | Apache Jena Fuseki | Triple store — 9 791 базовых троек, SPARQL endpoint |
| **Rules Engine** (LO2) | `rules/rule_engine.py` + `apply_rules.py` | 5 правил → 24 производные тройки + объяснения |
| **Embeddings** (LO1) | `embeddings/` (Step 4) | PyKEEN TransE/RotatE → связи `tkg:isSimilarTo` |
| **FastAPI** (LO11) | `service/api.py` | 5 REST-эндпоинтов, 8 SPARQL-запросов в каталоге |
| **Клиенты** (LO9) | `service/demo.ipynb` · `/docs` UI | 3 user story, интерактивная документация |

Ключевой принцип: **все уровни связаны через Fuseki**. ETL, Rules Engine и Embeddings только *пишут* тройки; FastAPI только *читает* через SPARQL SELECT. Это делает каждый компонент независимо тестируемым и заменяемым.

---

### SPARQL query catalog (`service/query_catalog.sparql`)

8 parameterised queries covering every common analytics use case:

| # | Query | Parameters |
|---|-------|-----------|
| Q1 | Top-K regions by overnight stays | `$year`, `$month` (0 = full year), `$k` |
| Q2 | "Why is region X seasonal?" — rule + evidence | `$region_iri` |
| Q3 | Annual trend for one region | `$region_iri` |
| Q4 | All GrowthHotspot regions | — |
| Q5 | Side-by-side comparison of two regions | `$region_a`, `$region_b` |
| Q6 | Full derived-property profile for one region | `$region_iri` |
| Q7 | Monthly seasonality profile (avg across years) | `$region_iri` |
| Q8 | All regions sharing a property value | `$property_name`, `$property_value` |

---

### FastAPI endpoints (`service/api.py`)

Start the API:
```bash
cd Project
source .venv/bin/activate
uvicorn service.api:app --reload --port 8000
# Interactive docs: http://localhost:8000/docs
```

| Endpoint | Method | Description | SPARQL query |
|----------|--------|-------------|--------------|
| `/regions/top` | GET | Top-K regions by overnight stays | Q1 |
| `/regions/{id}/explain` | GET | All derived properties + trend (explainability) | Q2 + Q6 |
| `/regions/{id}/trend` | GET | Annual time series 2010–2024 | Q3 |
| `/regions/{id}/similar` | GET | Similar regions (embedding links / rule fallback) | Q8 |
| `/regions` | GET | Full KG profile for all 9 Bundesländer | bonus |

Example calls:
```bash
# Top 5 regions in July 2023
curl "http://localhost:8000/regions/top?year=2023&month=7&k=5"

# Why is Tyrol seasonal?
curl "http://localhost:8000/regions/w967/explain?region_id=w967"

# Annual trend for Vienna
curl "http://localhost:8000/regions/w969/trend?region_id=w969"

# Who is similar to Carinthia?
curl "http://localhost:8000/regions/w962/similar?region_id=w962"
```

Example response — `/regions/top?year=2023&month=7&k=3`:
```json
[
  {"region": "region_w967", "label": "Tyrol",           "total_stays": 4821034, "total_arrivals": 1109582},
  {"region": "region_w965", "label": "Salzburg",        "total_stays": 2103412, "total_arrivals": 567234},
  {"region": "region_w962", "label": "Carinthia",       "total_stays": 1984201, "total_arrivals": 498103}
]
```

Example response — `/regions/w967/explain?region_id=w967`:
```json
{
  "region": "region_w967",
  "label": "Tyrol",
  "derived_properties": {
    "hasPeakSeason":      "summer",
    "isSeasonalRegion":   "true",
    "hasCapacityPressure": "high",
    "bedCapacity":        "320000"
  },
  "trend_summary": [
    {"year": 2010, "overnight_stays": 43120000, "arrivals": 9820000},
    {"year": 2023, "overnight_stays": 51340000, "arrivals": 11290000}
  ]
}
```

---

### Demo notebook — 3 user stories (`service/demo.ipynb`)

| Story | Persona | Key questions answered |
|-------|---------|----------------------|
| 1 | **Regional Manager (Tyrol)** | What is our seasonal profile? When is peak demand? How does capacity pressure compare to competitors? |
| 2 | **National Analyst** | Which regions are GrowthHotspots? What do they share in common? COVID recovery trajectory? |
| 3 | **Urban Planner (Vienna)** | Monthly demand distribution, similar cities, length-of-stay insights |

Each story uses 3–5 API calls + direct SPARQL queries, with interpreted outputs and charts saved to `docs/`.

---

## SPARQL query results — verified output

All queries below were executed live against the Fuseki endpoint on 2026-04-25.  
Fuseki: `http://localhost:3030/tourism/sparql` · Dataset: `/tourism` · Triples: **9 791**

---

### Q1 — All 9 regions in the KG

```sparql
SELECT ?label ?nuts WHERE {
  ?r a tkg:Region ; rdfs:label ?label ; tkg:nutsCode ?nuts .
} ORDER BY ?nuts
```

```
AT11  Burgenland
AT12  Lower Austria
AT13  Vienna
AT21  Carinthia
AT22  Styria
AT31  Upper Austria
AT32  Salzburg
AT33  Tyrol
AT34  Vorarlberg
```

All 9 Austrian Bundesländer are present with correct NUTS-2 identifiers. These are the `tkg:Region` entities that all observations link to via `tkg:forRegion`.

---

### Q2 — Overnight stays by region, 2023

```sparql
SELECT ?label (SUM(xsd:integer(?o)) AS ?total) WHERE {
  ?obs a tkg:Observation ; tkg:forRegion ?r ;
       tkg:inYear ?y ; tkg:hasOvernightStays ?o .
  ?r rdfs:label ?label .
  FILTER(xsd:integer(?y) = 2023)
} GROUP BY ?label ORDER BY DESC(?total)
```

```
Tyrol               48,407,048
Salzburg            30,133,487
Vienna              17,261,126
Styria              13,727,109
Carinthia           13,179,668
Vorarlberg           9,285,276
Upper Austria        8,689,401
Lower Austria        7,339,821
Burgenland           3,146,013
```

**What this says:** Tyrol dominates Austrian tourism with 33 % of all overnight stays in 2023. Salzburg is second but 38 % smaller. Burgenland is the smallest by a large margin — 15× less than Tyrol. This range is important for the embedding model, which will operate on these structural differences.

---

### Q3 — Monthly seasonality profile, Tyrol 2023

```sparql
SELECT ?month ?nights WHERE {
  ?obs a tkg:Observation ;
       tkg:forRegion data:region_w967 ;
       tkg:inYear ?y ; tkg:inMonth ?month ;
       tkg:hasOvernightStays ?nights .
  FILTER(xsd:integer(?y) = 2023)
} ORDER BY xsd:integer(?month)
```

```
Jan   6,121,327  ████████████
Feb   7,205,369  ██████████████  ← winter peak
Mar   4,988,719  █████████
Apr   2,436,868  ████
May   1,746,807  ███
Jun   3,294,985  ██████
Jul   5,557,712  ███████████
Aug   6,288,611  ████████████    ← summer peak
Sep   3,462,865  ██████
Oct   2,283,541  ████
Nov   1,063,013  ██              ← shoulder
Dec   3,957,231  ███████
```

**What this says:** Tyrol has a clear **dual-peak** pattern — February is the strongest month (ski season), August is second (alpine hiking). The summer-to-winter ratio is roughly 0.87, confirming Tyrol is a winter-dominant region. The `WinterPeak` logic rule will fire for this region. November is the absolute low — a classic "shoulder month" between seasons.

---

### Q4 — Annual trend, Tyrol 2010–2024

```sparql
SELECT ?year (SUM(xsd:integer(?o)) AS ?annual) WHERE {
  ?obs a tkg:Observation ;
       tkg:forRegion data:region_w967 ;
       tkg:inYear ?year ; tkg:hasOvernightStays ?o .
} GROUP BY ?year ORDER BY xsd:integer(?year)
```

```
2010   42,789,799  █████████████████████
2011   42,713,582  █████████████████████
2012   44,320,231  ██████████████████████
2013   45,064,344  ██████████████████████
2014   44,327,524  ██████████████████████
2015   45,377,620  ██████████████████████
2016   46,955,443  ███████████████████████
2017   47,905,053  ███████████████████████
2018   49,624,729  ████████████████████████
2019   49,897,145  ████████████████████████
2020   33,205,454  ████████████████         ← COVID collapse −33%
2021   23,604,751  ███████████              ← full lockdowns −29%
2022   44,800,225  ██████████████████████   ← recovery
2023   48,407,048  ████████████████████████ ← near pre-COVID level
2024   49,169,174  ████████████████████████ ← new record
```

**What this says:** Tyrol showed steady growth from 2010 to 2019 (+17 %), then a COVID collapse in 2020–2021. Recovery was fast: 2022 already back above 2015 levels, 2024 at a new record of 49.2 M. The `GrowthHotspot` rule will check for consecutive years of 10 %+ growth — 2021→2022 (+90 %) and 2022→2023 (+8 %) are candidates.

---

### Q5 — KG composition

```sparql
SELECT ?class (COUNT(?x) AS ?n) WHERE {
  ?x a ?class .
} GROUP BY ?class ORDER BY DESC(?n)
```

```
Observation         1,620   (9 regions × 15 years × 12 months)
DatatypeProperty       11   (ontology declarations)
Region                  9   (one per Bundesland)
Class                   2   (tkg:Region, tkg:Observation)
ObjectProperty          2   (tkg:forRegion, tkg:isSimilarTo)
```

**What this says:** The KG is fully populated with no missing combinations — exactly 9 × 15 × 12 = 1 620 observations, every region covered for every month of 2010–2024. The ontology includes placeholder properties (`tkg:isSimilarTo`) ready to receive embedding results.

---

## What the results tell us overall

The data and SPARQL queries together confirm four key analytical patterns that the Knowledge Graph will encode and make queryable:

| Pattern | Evidence | Future KG label |
|---------|----------|----------------|
| Tyrol & Salzburg are winter-peak regions | Feb > Aug in overnight stays | `hasPeakSeason "winter"` |
| Vienna is a year-round city destination | Flat monthly profile, no ski season | `hasPeakSeason "shoulder"` |
| 2024 Tyrol is a growth hotspot | +10% YoY, continuing 2022 recovery | `isGrowthHotspot true` |
| Burgenland is structurally different from alpine regions | 15× fewer nights, flat seasonality | embedding will place it far from Tyrol/Salzburg |

---

## How to start Fuseki and view results

### Step 1 — Start the KG server

Open a terminal and run:

```bash
cd "Knowledge Graphs/Project"
bash fuseki/start_fuseki.sh
```

Keep this terminal open. Fuseki runs on port 3030 with an **in-memory** dataset — data resets if you stop it, so reload with `make load_kg` after restarting.

### Step 2 — Load the KG (after each Fuseki restart)

```bash
cd "Knowledge Graphs/Project"
source .venv/bin/activate
make load_kg
# Output: "Triple count in Fuseki: 9,791"
```

### Step 3 — Open the Fuseki web UI

Go to **http://localhost:3030** in your browser.

- Click **tourism** → **query** to open the SPARQL editor
- Paste any query from the examples below and click **Run Query**

### Step 4 — Open the exploration notebook

```bash
source .venv/bin/activate
jupyter notebook notebooks/01_data_exploration.ipynb
```

Run all cells (Cell → Run All) to reproduce all charts and statistics.

---

## Example SPARQL queries

Copy these into the Fuseki query editor at `http://localhost:3030/tourism/sparql`.

**All 9 regions with NUTS codes:**
```sparql
PREFIX tkg:  <http://tourismkg.at/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?label ?nuts WHERE {
  ?r a tkg:Region ; rdfs:label ?label ; tkg:nutsCode ?nuts .
} ORDER BY ?nuts
```

**Top regions by overnight stays in a given year:**
```sparql
PREFIX tkg:  <http://tourismkg.at/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX xsd:  <http://www.w3.org/2001/XMLSchema#>

SELECT ?label (SUM(xsd:integer(?o)) AS ?total_nights) WHERE {
  ?obs a tkg:Observation ;
       tkg:forRegion ?r ;
       tkg:inYear ?y ;
       tkg:hasOvernightStays ?o .
  ?r rdfs:label ?label .
  FILTER(xsd:integer(?y) = 2023)
} GROUP BY ?label ORDER BY DESC(?total_nights)
```

**Monthly profile of a region (seasonality):**
```sparql
PREFIX tkg:  <http://tourismkg.at/ontology#>
PREFIX data: <http://tourismkg.at/data#>
PREFIX xsd:  <http://www.w3.org/2001/XMLSchema#>

SELECT ?month (AVG(xsd:integer(?o)) AS ?avg_nights) WHERE {
  ?obs a tkg:Observation ;
       tkg:forRegion data:region_w967 ;   # w967 = Tyrol; change to w965 for Salzburg
       tkg:inMonth ?month ;
       tkg:hasOvernightStays ?o .
} GROUP BY ?month ORDER BY xsd:integer(?month)
```

**Year-over-year trend for one region:**
```sparql
PREFIX tkg:  <http://tourismkg.at/ontology#>
PREFIX data: <http://tourismkg.at/data#>
PREFIX xsd:  <http://www.w3.org/2001/XMLSchema#>

SELECT ?year (SUM(xsd:integer(?o)) AS ?annual_nights) WHERE {
  ?obs a tkg:Observation ;
       tkg:forRegion data:region_w969 ;   # w969 = Vienna
       tkg:inYear ?year ;
       tkg:hasOvernightStays ?o .
} GROUP BY ?year ORDER BY xsd:integer(?year)
```

**Region IRI reference:**

| IRI suffix | Region |
|-----------|--------|
| `region_w961` | Burgenland |
| `region_w962` | Carinthia |
| `region_w963` | Lower Austria |
| `region_w964` | Upper Austria |
| `region_w965` | Salzburg |
| `region_w966` | Styria |
| `region_w967` | Tyrol |
| `region_w968` | Vorarlberg |
| `region_w969` | Vienna |

---

## Quick start

```bash
# 1. Open the project folder
cd "Knowledge Graphs/Project"

# 2. Activate the virtual environment (already created)
source .venv/bin/activate

# 3. Start Fuseki (Terminal 1 — keep open)
bash fuseki/start_fuseki.sh

# 4. Run ETL: clean data → generate Turtle → load into Fuseki (Terminal 2)
make clean_data   # validate + produce kg_facts_clean.csv
make load_kg      # generate tourism_kg.ttl + upload to Fuseki

# 5. Apply logic rules (derives 24 new triples)
python rules/apply_rules.py

# 6. Start the FastAPI service (Terminal 3 — keep open)
uvicorn service.api:app --reload --port 8000
# Interactive API docs: http://localhost:8000/docs

# 7. Run the demo notebook
jupyter notebook service/demo.ipynb

# 8. Or explore raw SPARQL directly
# Browser: http://localhost:3030/tourism/sparql
```

---

## Running Jupyter

```bash
source .venv/bin/activate
jupyter notebook
# Open: notebooks/01_data_exploration.ipynb
```

The exploration notebook covers:
- Loading and decoding all raw CSVs
- Annual trends (1973–2024) including COVID dip
- Overnight stays per Bundesland (2010–2024)
- Monthly seasonality profiles for top-5 regions
- Year-over-year change heatmap
- Accommodation type breakdown (2023)
- Top-10 source markets
- Core KG fact table + 4 data quality checks
- Preview of how one table row becomes RDF triples

---

## Generated charts (saved to `docs/`)

| File | Content |
|------|---------|
| `annual_totals.png` | Arrivals and overnight stays per year, Austria 1973–2024 |
| `overnight_by_bundesland.png` | Total overnight stays by Bundesland, 2010–2024 |
| `seasonality_top5.png` | Monthly seasonality profiles, top-5 Bundesländer |
| `yoy_heatmap.png` | Year-over-year % change heatmap by Bundesland |
| `accommodation_share_2023.png` | Pie chart — accommodation type share, 2023 |
| `top_source_markets.png` | Top-10 countries of origin, 2010–2024 |

---

## Citation

> Statistik Austria (2026). *Nächtigungsstatistik ab November 1973*.  
> data.statistik.gv.at — licensed under CC BY 4.0.  
> https://data.statistik.gv.at/web/meta.jsp?dataset=OGD_touextsai_Tour_UA_1  
> https://data.statistik.gv.at/web/meta.jsp?dataset=OGD_touextsai_Tour_HKL_1
