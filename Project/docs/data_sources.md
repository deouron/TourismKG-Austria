# Data Sources — TourismKG Austria

All data is published by **Statistik Austria** under [Creative Commons Attribution 4.0 (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/).  
Full citation: *Datenquelle: Statistik Austria — data.statistik.gv.at*

---

## Dataset 1 — Overnight stays by accommodation type and Bundesland

| Field | Value |
|-------|-------|
| **Title (DE)** | Nächtigungsstatistik ab November 1973 — Nächtigungen nach Unterkunftsarten und Bundesländern |
| **Title (EN)** | Accommodation statistics as of November 1973 by type of accommodation and federal provinces |
| **Dataset ID** | `OGD_touextsai_Tour_UA_1` |
| **Metadata page** | https://data.statistik.gv.at/web/meta.jsp?dataset=OGD_touextsai_Tour_UA_1 |
| **Update frequency** | Monthly |
| **Last updated** | April 10, 2026 |

### Files downloaded

| File | Description | URL |
|------|-------------|-----|
| `OGD_touextsai_Tour_UA_1.csv` | Main data (78,271 rows) | https://data.statistik.gv.at/data/OGD_touextsai_Tour_UA_1.csv |
| `OGD_touextsai_Tour_UA_1_HEADER.csv` | Column names and descriptions | https://data.statistik.gv.at/data/OGD_touextsai_Tour_UA_1_HEADER.csv |
| `codelist_season_month.csv` | Time codes (YYYYMM format) | https://data.statistik.gv.at/data/OGD_touextsai_Tour_UA_1_C-SDB_TIT-0.csv |
| `codelist_bundesland.csv` | 9 Austrian federal provinces | https://data.statistik.gv.at/data/OGD_touextsai_Tour_UA_1_C-W96-0.csv |
| `codelist_accommodation_type.csv` | 20 accommodation categories | https://data.statistik.gv.at/data/OGD_touextsai_Tour_UA_1_C-BBTR-0.csv |

### Columns

| Column | Type | Description |
|--------|------|-------------|
| `C-SDB_TIT-0` | `int` (YYYYMM) | Season/Tourism Month — e.g. `202308` = August 2023 |
| `C-W96-0` | `string` | Bundesland code — e.g. `W96-7` = Tyrol |
| `C-BBTR-0` | `string` | Accommodation type code — e.g. `BBTR-01` = 4/5-star hotel |
| `F-ANK` | `int` | Arrivals (Ankünfte) |
| `F-UEB` | `int` | Overnight stays (Übernachtungen) |

---

## Dataset 2 — Overnight stays by country of origin and Bundesland

| Field | Value |
|-------|-------|
| **Title (DE)** | Nächtigungsstatistik ab November 1973 — Nächtigungen nach Herkunftsländern und Bundesländern |
| **Title (EN)** | Accommodation statistics as of November 1973 by country of origin and federal provinces |
| **Dataset ID** | `OGD_touextsai_Tour_HKL_1` |
| **Metadata page** | https://data.statistik.gv.at/web/meta.jsp?dataset=OGD_touextsai_Tour_HKL_1 |
| **Update frequency** | Monthly |
| **Last updated** | April 10, 2026 |

### Files downloaded

| File | Description | URL |
|------|-------------|-----|
| `OGD_touextsai_Tour_HKL_1.csv` | Main data (~300k rows) | https://data.statistik.gv.at/data/OGD_touextsai_Tour_HKL_1.csv |
| `OGD_touextsai_Tour_HKL_1_HEADER.csv` | Column names and descriptions | https://data.statistik.gv.at/data/OGD_touextsai_Tour_HKL_1_HEADER.csv |
| `codelist_season_month.csv` | Time codes (YYYYMM format) | https://data.statistik.gv.at/data/OGD_touextsai_Tour_HKL_1_C-SDB_TIT-0.csv |
| `codelist_bundesland.csv` | 9 Austrian federal provinces | https://data.statistik.gv.at/data/OGD_touextsai_Tour_HKL_1_C-W96-0.csv |
| `codelist_origin_country.csv` | ~50 countries of origin | https://data.statistik.gv.at/data/OGD_touextsai_Tour_HKL_1_C-C93-2.csv |

### Columns

| Column | Type | Description |
|--------|------|-------------|
| `C-SDB_TIT-0` | `int` (YYYYMM) | Season/Tourism Month |
| `C-W96-0` | `string` | Bundesland code |
| `C-C93-2` | `string` | Country of origin code — e.g. `01` = Austria (domestic) |
| `F-ANK` | `int` | Arrivals |
| `F-UEB` | `int` | Overnight stays |

---

## Bundesländer reference

| Code | German name | English name | NUTS code |
|------|------------|--------------|-----------|
| W96-1 | Burgenland | Burgenland | AT11 |
| W96-2 | Kärnten | Carinthia | AT21 |
| W96-3 | Niederösterreich | Lower Austria | AT12 |
| W96-4 | Oberösterreich | Upper Austria | AT31 |
| W96-5 | Salzburg | Salzburg | AT32 |
| W96-6 | Steiermark | Styria | AT22 |
| W96-7 | Tirol | Tyrol | AT33 |
| W96-8 | Vorarlberg | Vorarlberg | AT34 |
| W96-9 | Wien | Vienna | AT13 |

---

## KG Scope

For this project, the data is filtered to **2010–2024** (15 years × 9 regions × 12 months = **1,620 monthly observations**) to keep the scope manageable while covering pre/post-COVID dynamics and meaningful seasonality patterns.

The processed KG fact table is saved to: `data/processed/kg_facts_2010_2024.csv`
