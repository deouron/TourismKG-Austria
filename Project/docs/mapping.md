# KG Mapping — CSV Columns to RDF Classes and Properties

**Project:** TourismKG Austria  
**Source:** Statistik Austria — `OGD_touextsai_Tour_UA_1` (overnight stays by accommodation type and Bundesland)  
**KG base namespace:** `http://tourismkg.at/ontology#` (prefix `tkg:`)  
**Data namespace:** `http://tourismkg.at/data#` (prefix `data:`)

---

## 1. Source schema → KG classes

The flat CSV fact table maps to two RDF classes:

| CSV concept | RDF class | IRI pattern | Example |
|-------------|-----------|-------------|---------|
| One Austrian Bundesland (region) | `tkg:Region` | `data:region_w96{N}` | `data:region_w961` |
| One row: (region, year, month, values) | `tkg:Observation` | `data:obs_w96{N}_{YYYY}_{MM}` | `data:obs_w961_2023_08` |

---

## 2. Column-by-column mapping

### Dataset 1 — `kg_facts_2010_2024.csv` (core fact table)

| CSV column | Source field | RDF property | Domain | Range | Example value |
|------------|-------------|--------------|--------|-------|---------------|
| `bundesland_code` | `C-W96-0` | `tkg:bundeslandCode` | `tkg:Region` | `xsd:string` | `"W96-7"` |
| `bundesland` | lookup label | `rdfs:label` | `tkg:Region` | `xsd:string` | `"Tyrol"` |
| — | derived from `bundesland_code` | `tkg:nutsCode` | `tkg:Region` | `xsd:string` | `"AT33"` |
| `year` | first 4 chars of `C-SDB_TIT-0` | `tkg:inYear` | `tkg:Observation` | `xsd:integer` | `2023` |
| `month` | last 2 chars of `C-SDB_TIT-0` | `tkg:inMonth` | `tkg:Observation` | `xsd:integer` | `8` |
| `arrivals` | `F-ANK` (aggregated over acc. types) | `tkg:hasArrivals` | `tkg:Observation` | `xsd:integer` | `423100` |
| `overnight_stays` | `F-UEB` (aggregated over acc. types) | `tkg:hasOvernightStays` | `tkg:Observation` | `xsd:integer` | `1842301` |

**Join property** (links Observation to Region):

| Relationship | RDF property | Domain | Range |
|-------------|--------------|--------|-------|
| Observation belongs to a Region | `tkg:forRegion` | `tkg:Observation` | `tkg:Region` |

---

## 3. IRI construction rules

```
Region IRI:
  data:region_{bl_code_normalised}
  where bl_code_normalised = bl_code.lower().replace('-', '')
  Example: "W96-7" → data:region_w967

Observation IRI:
  data:obs_{bl_code_normalised}_{year}_{month:02d}
  Example: (W96-7, 2023, 8) → data:obs_w967_2023_08
```

---

## 4. Bundesland code reference

| CSV code | Label (EN) | NUTS-2 | KG IRI |
|----------|-----------|--------|--------|
| `W96-1` | Burgenland | AT11 | `data:region_w961` |
| `W96-2` | Carinthia | AT21 | `data:region_w962` |
| `W96-3` | Lower Austria | AT12 | `data:region_w963` |
| `W96-4` | Upper Austria | AT31 | `data:region_w964` |
| `W96-5` | Salzburg | AT32 | `data:region_w965` |
| `W96-6` | Styria | AT22 | `data:region_w966` |
| `W96-7` | Tyrol | AT33 | `data:region_w967` |
| `W96-8` | Vorarlberg | AT34 | `data:region_w968` |
| `W96-9` | Vienna | AT13 | `data:region_w969` |

---

## 5. Derived properties (added by rules, not ETL)

These properties are **not present in the source CSV** — they are computed by the SPARQL CONSTRUCT rules in `rules/tourism_rules.sparql` and materialised into the KG.

| Derived property | Type | Values | Set by rule |
|-----------------|------|--------|-------------|
| `tkg:hasPeakSeason` | `tkg:Region` → `xsd:string` | `"winter"` / `"summer"` / `"shoulder"` | `WinterPeak`, `SummerPeak` |
| `tkg:isSeasonalRegion` | `tkg:Region` → `xsd:boolean` | `true` | `SeasonalRegion` |
| `tkg:isGrowthHotspot` | `tkg:Region` → `xsd:boolean` | `true` | `GrowthHotspot` |
| `tkg:hasCapacityPressure` | `tkg:Region` → `xsd:string` | `"high"` / `"medium"` | `CapacityPressure` |
| `tkg:isHighlyVolatile` | `tkg:Region` → `xsd:boolean` | `true` | `HighlyVolatile` |
| `tkg:isSimilarTo` | `tkg:Region` → `tkg:Region` | — | Embeddings script |

---

## 6. Full Turtle example

One row of `kg_facts_clean.csv`:

```
bundesland_code,bundesland,year,month,arrivals,overnight_stays
W96-7,Tyrol <AT33>,2023,8,1109582,4821034
```

becomes:

```turtle
data:region_w967
    a tkg:Region ;
    rdfs:label          "Tyrol"^^xsd:string ;
    tkg:nutsCode        "AT33"^^xsd:string ;
    tkg:bundeslandCode  "W96-7"^^xsd:string .

data:obs_w967_2023_08
    a tkg:Observation ;
    tkg:forRegion         data:region_w967 ;
    tkg:inYear            2023^^xsd:integer ;
    tkg:inMonth           8^^xsd:integer ;
    tkg:hasOvernightStays 4821034^^xsd:integer ;
    tkg:hasArrivals       1109582^^xsd:integer .
```

After rules run, the Region entity is enriched:

```turtle
data:region_w967
    tkg:hasPeakSeason    "summer"^^xsd:string ;
    tkg:isSeasonalRegion true^^xsd:boolean .
```

---

## 7. Why this model

- **Observation pattern** (instead of attaching values directly to Region) allows multiple measurements per region and makes temporal queries natural: `?obs tkg:forRegion ?r ; tkg:inYear ?y ; tkg:inMonth ?m`.
- **NUTS codes** on Region entities enable future joining with external datasets (Eurostat, Wikidata) using the same identifier system.
- **Derived properties on Region** (not Observation) keeps the rule outputs at the right granularity — a region is seasonal across all its observations, not per individual month.
