# TourismKG Austria
### A Knowledge Graph for Regional Tourism Analytics and Seasonality

**Course:** Knowledge Graphs (6 ECTS) — TU Wien, 2026S  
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

```
Project/
├── README.md
├── Makefile                         # run_all: download → clean → load → rules → embeddings
│
├── data/
│   ├── raw/
│   │   ├── overnight_stays_by_accommodation/   # Dataset 1 (5 CSV files)
│   │   └── overnight_stays_by_origin/          # Dataset 2 (5 CSV files)
│   └── processed/
│       ├── kg_facts_2010_2024.csv              # Core fact table for KG
│       ├── bundesland_lookup.csv
│       ├── accommodation_type_lookup.csv
│       └── origin_country_lookup.csv
│
├── docs/
│   ├── data_sources.md              # Full data source documentation
│   ├── data_dictionary.md           # Field descriptions, granularity, gaps
│   ├── mapping.md                   # CSV columns → KG classes/properties
│   ├── data_model_comparison.md     # RDF vs. PG vs. Relational (LO4)
│   ├── architecture.png             # System diagram (LO5)
│   └── reasoning_strategy.md        # Materialization approach (LO6)
│
├── etl/
│   ├── download.py                  # Fetch CSVs from data.statistik.gv.at
│   ├── clean.py                     # 4 validation checks + cleaning
│   ├── load_kg.py                   # Generate Turtle + load into Fuseki
│   └── validation_report.py         # Pipeline log: rows in/out, errors
│
├── rules/
│   ├── tourism_rules.sparql         # 5 SPARQL CONSTRUCT rules
│   ├── rules_doc.md                 # Thresholds, rationale, sensitivity
│   └── explain.py                   # Explanation traces per derived fact
│
├── embeddings/
│   ├── train_embeddings.py          # TransE/RotatE via PyKEEN
│   ├── similar_regions.py           # Top-5 similar regions per Bundesland
│   └── sanity_checks.ipynb          # Embedding quality validation
│
├── service/
│   ├── api.py                       # FastAPI with 4 endpoints
│   ├── query_catalog.sparql         # 8 parameterised SPARQL queries
│   └── demo.ipynb                   # 3 user story walkthroughs
│
├── evolution/
│   └── update_kg.py                 # Add new month → recompute derived facts
│
├── tests/
│   └── test_rules.py                # ≥10 unit tests for rule logic
│
└── notebooks/
    ├── 01_data_exploration.ipynb    # ← START HERE: data overview + charts
    └── final_report.ipynb           # Portfolio report + LO evidence table
```

---

## Quick start

```bash
# 1. Clone / open the project folder
cd "Knowledge Graphs/Project"

# 2. Create virtual environment
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 3. Explore the data (no Fuseki needed)
jupyter notebook notebooks/01_data_exploration.ipynb

# 4. Run the full pipeline (requires Fuseki running on localhost:3030)
make run_all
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
