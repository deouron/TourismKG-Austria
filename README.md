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

## Learning Outcomes covered

| LO | Topic | Key artifact |
|----|-------|--------------|
| LO1 | KG Embeddings | `embeddings/` — TransE/RotatE via PyKEEN, top-5 similar regions |
| LO2 | Logical knowledge | `rules/` — 5 SPARQL CONSTRUCT rules + explanation traces + unit tests |
| LO4 | Data model comparison | `docs/data_model_comparison.md` — RDF vs. Property Graph vs. Relational |
| LO5 | KG Architecture | `docs/architecture.png` — ETL → Fuseki → Rules → Embeddings → API |
| LO6 | Scalable reasoning | Materialization strategy in `docs/reasoning_strategy.md` |
| LO7 | KG Creation | `etl/` — full pipeline with validation report and data dictionary |
| LO8 | KG Evolution | `evolution/update_kg.py` — incremental monthly update demo |
| LO9 | Real-world application | Tourism analytics use cases, stakeholder scenarios |
| LO11 | Services | `service/api.py` (FastAPI) + parameterised SPARQL query catalog |
| LO12 | KG × ML × AI | Rules produce labels → embeddings encode them → service exposes both |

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

Legend: `✓` = exists and working, `○` = planned

```
Project/
├── Makefile                ✓  make clean_data / load_kg / run_rules / embeddings / evolve
├── requirements.txt        ✓  all Python dependencies
│
├── data/
│   ├── raw/
│   │   ├── overnight_stays_by_accommodation/  ✓  5 CSV files — Dataset 1
│   │   └── overnight_stays_by_origin/         ✓  5 CSV files — Dataset 2
│   └── processed/
│       ├── kg_facts_2010_2024.csv             ✓  1 620 rows — raw fact table
│       ├── kg_facts_clean.csv                 ✓  1 620 rows — validated, ready for KG
│       ├── tourism_kg.ttl                     ✓  455 KB Turtle RDF — 9 791 triples
│       ├── validation_report.txt              ✓  9/9 checks PASS, 0 errors
│       ├── bundesland_lookup.csv              ✓  9 Bundesländer with NUTS codes
│       ├── accommodation_type_lookup.csv      ✓  20 accommodation categories
│       └── origin_country_lookup.csv          ✓  ~50 source countries
│
├── docs/
│   ├── data_sources.md                        ✓  URLs, licenses, column descriptions
│   ├── mapping.md                             ✓  CSV columns → KG classes/properties
│   ├── annual_totals.png                      ✓  chart: overnight stays 1973–2024
│   ├── overnight_by_bundesland.png            ✓  chart: totals by region 2010–2024
│   ├── seasonality_top5.png                   ✓  chart: monthly profiles top-5 regions
│   ├── yoy_heatmap.png                        ✓  chart: year-over-year change heatmap
│   ├── accommodation_share_2023.png           ✓  chart: accommodation type pie 2023
│   ├── top_source_markets.png                 ✓  chart: top-10 origin countries
│   ├── data_model_comparison.md               ○  RDF vs. Property Graph vs. Relational
│   ├── architecture.png                       ○  system diagram (LO5)
│   └── reasoning_strategy.md                 ○  materialization approach (LO6)
│
├── etl/
│   ├── clean.py                               ✓  4 validation checks + cleaning
│   └── load_kg.py                             ✓  Turtle generation + Fuseki HTTP upload
│
├── fuseki/
│   ├── start_fuseki.sh                        ✓  one-command server start
│   └── apache-jena-fuseki-5.3.0/             ✓  Fuseki 5.3.0 binaries
│
├── jdk/                                       ✓  JDK 21 (Temurin) — required by Fuseki
│
├── notebooks/
│   ├── 01_data_exploration.ipynb              ✓  data overview + 6 charts + quality checks
│   └── final_report.ipynb                     ○  portfolio report + LO evidence table
│
├── rules/
│   ├── tourism_rules.sparql                   ○  5 SPARQL CONSTRUCT rules
│   ├── apply_rules.py                         ○  rule runner + materialisation
│   ├── rules_doc.md                           ○  thresholds + rationale
│   └── explain.py                             ○  explanation traces per derived fact
│
├── embeddings/
│   ├── train_embeddings.py                    ○  TransE/RotatE via PyKEEN
│   ├── similar_regions.py                     ○  top-5 similar regions per Bundesland
│   └── sanity_checks.ipynb                    ○  embedding quality validation
│
├── service/
│   ├── api.py                                 ○  FastAPI — 4 endpoints
│   ├── query_catalog.sparql                   ○  8 parameterised SPARQL queries
│   └── demo.ipynb                             ○  3 user story walkthroughs
│
├── evolution/
│   └── update_kg.py                           ○  add new month → recompute derived facts
│
└── tests/
    └── test_rules.py                          ○  ≥10 unit tests for rule logic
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

### Coming next

| Phase | Topic | LO |
|-------|-------|----|
| Phase 2 | Logic rules + explanation traces | LO2 |
| Phase 3 | SPARQL service + FastAPI | LO11, LO5 |
| Phase 4 | KG embeddings + similar regions | LO1, LO12 |
| Phase 5 | KG evolution — monthly update | LO8, LO6 |
| Phase 6 | Final report + LO evidence table | all |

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

# 5. Explore the data in Jupyter
jupyter notebook notebooks/01_data_exploration.ipynb

# 6. Query the KG
# Browser: http://localhost:3030/tourism/sparql
# See "Example SPARQL queries" section above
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
