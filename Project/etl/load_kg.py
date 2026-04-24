"""
ETL Step 2 — Generate Turtle and Load into Apache Jena Fuseki
=============================================================
Input:  data/processed/kg_facts_clean.csv
        data/processed/bundesland_lookup.csv
Output: data/processed/tourism_kg.ttl   (Turtle RDF file)
        Loaded into Fuseki dataset at FUSEKI_URL/tourism

Turtle structure per observation:
    tkg:obs_w961_2023_08  a tkg:Observation ;
        tkg:forRegion         tkg:region_w961 ;
        tkg:inYear            2023 ;
        tkg:inMonth           8 ;
        tkg:hasOvernightStays 1842301 ;
        tkg:hasArrivals       423100 .

Region entities:
    tkg:region_w961  a tkg:Region ;
        rdfs:label           "Burgenland" ;
        tkg:nutsCode         "AT11" ;
        tkg:bundeslandCode   "W96-1" .

Usage:
    python etl/load_kg.py                  # generate TTL + load into Fuseki
    python etl/load_kg.py --ttl-only       # only write the .ttl file
    python etl/load_kg.py --load-only      # only (re)load existing .ttl
"""

import argparse
import re
import sys
import time
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------------------
# Paths and constants
# ---------------------------------------------------------------------------
ROOT       = Path(__file__).resolve().parent.parent
FACTS_IN   = ROOT / "data" / "processed" / "kg_facts_clean.csv"
BL_LOOKUP  = ROOT / "data" / "processed" / "bundesland_lookup.csv"
TTL_OUT    = ROOT / "data" / "processed" / "tourism_kg.ttl"

FUSEKI_URL     = "http://localhost:3030"
FUSEKI_DATASET = "tourism"

TKG_PREFIX  = "http://tourismkg.at/ontology#"
DATA_PREFIX = "http://tourismkg.at/data#"
RDFS_PREFIX = "http://www.w3.org/2000/01/rdf-schema#"
OWL_PREFIX  = "http://www.w3.org/2002/07/owl#"
XSD_PREFIX  = "http://www.w3.org/2001/XMLSchema#"

# NUTS codes for each Bundesland code
NUTS_MAP = {
    "W96-1": "AT11", "W96-2": "AT21", "W96-3": "AT12",
    "W96-4": "AT31", "W96-5": "AT32", "W96-6": "AT22",
    "W96-7": "AT33", "W96-8": "AT34", "W96-9": "AT13",
}

MONTH_NAMES = {
    1: "January", 2: "February", 3: "March", 4: "April",
    5: "May", 6: "June", 7: "July", 8: "August",
    9: "September", 10: "October", 11: "November", 12: "December",
}


# ---------------------------------------------------------------------------
# IRI helpers
# ---------------------------------------------------------------------------
def region_id(bl_code: str) -> str:
    """W96-1 → region_w961"""
    return "region_" + bl_code.lower().replace("-", "")


def obs_id(bl_code: str, year: int, month: int) -> str:
    """W96-1, 2023, 8 → obs_w961_2023_08"""
    return f"obs_{bl_code.lower().replace('-', '')}_{year}_{month:02d}"


def short_label(name: str) -> str:
    """'Burgenland <AT11>' → 'Burgenland'"""
    return re.sub(r"\s*<[^>]+>", "", name).strip()


# ---------------------------------------------------------------------------
# Turtle generation
# ---------------------------------------------------------------------------
def build_turtle(df: pd.DataFrame, bl_df: pd.DataFrame) -> str:
    lines: list[str] = []

    # --- Prefixes ---
    lines += [
        f"@prefix tkg:  <{TKG_PREFIX}> .",
        f"@prefix data: <{DATA_PREFIX}> .",
        f"@prefix rdfs: <{RDFS_PREFIX}> .",
        f"@prefix owl:  <{OWL_PREFIX}> .",
        f"@prefix xsd:  <{XSD_PREFIX}> .",
        "",
    ]

    # --- Ontology header ---
    lines += [
        "# ============================================================",
        "# TourismKG Austria — Ontology declarations",
        "# ============================================================",
        "",
        "tkg:Region a owl:Class ;",
        '    rdfs:label "Region" .',
        "",
        "tkg:Observation a owl:Class ;",
        '    rdfs:label "Observation" .',
        "",
        "tkg:forRegion a owl:ObjectProperty ;",
        '    rdfs:label "for region" ;',
        "    rdfs:domain tkg:Observation ;",
        "    rdfs:range  tkg:Region .",
        "",
        "tkg:isSimilarTo a owl:ObjectProperty ;",
        '    rdfs:label "is similar to" ;',
        "    rdfs:domain tkg:Region ;",
        "    rdfs:range  tkg:Region .",
        "",
        "tkg:inYear a owl:DatatypeProperty ;",
        "    rdfs:domain tkg:Observation ;",
        "    rdfs:range  xsd:integer .",
        "",
        "tkg:inMonth a owl:DatatypeProperty ;",
        "    rdfs:domain tkg:Observation ;",
        "    rdfs:range  xsd:integer .",
        "",
        "tkg:hasOvernightStays a owl:DatatypeProperty ;",
        "    rdfs:domain tkg:Observation ;",
        "    rdfs:range  xsd:integer .",
        "",
        "tkg:hasArrivals a owl:DatatypeProperty ;",
        "    rdfs:domain tkg:Observation ;",
        "    rdfs:range  xsd:integer .",
        "",
        "tkg:nutsCode a owl:DatatypeProperty ;",
        "    rdfs:domain tkg:Region ;",
        "    rdfs:range  xsd:string .",
        "",
        "tkg:bundeslandCode a owl:DatatypeProperty ;",
        "    rdfs:domain tkg:Region ;",
        "    rdfs:range  xsd:string .",
        "",
        "# Derived properties (filled by rules/embeddings)",
        "tkg:hasPeakSeason    a owl:DatatypeProperty .",
        "tkg:isSeasonalRegion a owl:DatatypeProperty .",
        "tkg:isGrowthHotspot  a owl:DatatypeProperty .",
        "tkg:hasCapacityPressure a owl:DatatypeProperty .",
        "tkg:isHighlyVolatile a owl:DatatypeProperty .",
        "",
    ]

    # --- Region entities ---
    lines += [
        "# ============================================================",
        "# Region entities (9 Austrian Bundesländer)",
        "# ============================================================",
        "",
    ]
    for _, row in bl_df.iterrows():
        code = str(row["code"]).strip()
        if not code.startswith("W96-"):
            continue
        label = short_label(str(row.get("name_en", row.get("name_de", code))))
        nuts  = NUTS_MAP.get(code, "")
        rid   = region_id(code)
        lines += [
            f"data:{rid}",
            f'    a tkg:Region ;',
            f'    rdfs:label "{label}" ;',
            f'    tkg:nutsCode "{nuts}" ;',
            f'    tkg:bundeslandCode "{code}" .',
            "",
        ]

    # --- Observation triples ---
    lines += [
        "# ============================================================",
        f"# Observations ({len(df):,} rows — 9 regions × 15 years × 12 months)",
        "# ============================================================",
        "",
    ]
    for _, row in df.iterrows():
        bl_code = str(row["bundesland_code"]).strip()
        year    = int(row["year"])
        month   = int(row["month"])
        onight  = int(row["overnight_stays"])
        arr     = int(row["arrivals"])
        oid     = obs_id(bl_code, year, month)
        rid     = region_id(bl_code)
        lines += [
            f"data:{oid}",
            f"    a tkg:Observation ;",
            f"    tkg:forRegion         data:{rid} ;",
            f'    tkg:inYear            "{year}"^^xsd:integer ;',
            f'    tkg:inMonth           "{month}"^^xsd:integer ;',
            f'    tkg:hasOvernightStays "{onight}"^^xsd:integer ;',
            f'    tkg:hasArrivals       "{arr}"^^xsd:integer .',
            "",
        ]

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Fuseki loader
# ---------------------------------------------------------------------------
def load_into_fuseki(ttl_path: Path, fuseki_url: str, dataset: str) -> None:
    try:
        import requests
    except ImportError:
        print("  'requests' not installed — run: pip install requests")
        sys.exit(1)

    upload_url = f"{fuseki_url}/{dataset}/data"
    print(f"  Uploading {ttl_path.name} ({ttl_path.stat().st_size / 1024:.0f} KB) to {upload_url} ...")

    # Clear existing data first
    sparql_update_url = f"{fuseki_url}/{dataset}/update"
    clear_query = "CLEAR ALL"
    resp = requests.post(
        sparql_update_url,
        data={"update": clear_query},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    if resp.status_code in (200, 204):
        print("  Existing graph cleared.")
    else:
        print(f"  Warning: CLEAR ALL returned {resp.status_code} — {resp.text[:200]}")

    # Upload Turtle
    with open(ttl_path, "rb") as f:
        resp = requests.put(
            upload_url,
            data=f,
            headers={"Content-Type": "text/turtle; charset=utf-8"},
        )

    if resp.status_code in (200, 201, 204):
        print(f"  Upload successful (HTTP {resp.status_code})")
    else:
        print(f"  Upload failed: HTTP {resp.status_code}", file=sys.stderr)
        print(f"  Response: {resp.text[:500]}", file=sys.stderr)
        sys.exit(1)

    # Verify triple count
    time.sleep(0.5)
    query_url = f"{fuseki_url}/{dataset}/sparql"
    count_query = "SELECT (COUNT(*) AS ?n) WHERE { ?s ?p ?o }"
    resp = requests.get(query_url, params={"query": count_query},
                        headers={"Accept": "application/sparql-results+json"})
    if resp.status_code == 200:
        count = resp.json()["results"]["bindings"][0]["n"]["value"]
        print(f"  Triple count in Fuseki: {int(count):,}")
    else:
        print(f"  Could not verify triple count: {resp.status_code}")


def check_fuseki_running(fuseki_url: str) -> bool:
    try:
        import requests
        resp = requests.get(f"{fuseki_url}/$/ping", timeout=3)
        return resp.status_code == 200
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Generate Turtle and load into Fuseki")
    parser.add_argument("--ttl-only",  action="store_true", help="Only write .ttl, skip Fuseki")
    parser.add_argument("--load-only", action="store_true", help="Skip generation, only load existing .ttl")
    parser.add_argument("--fuseki",    default=FUSEKI_URL,     help=f"Fuseki base URL (default: {FUSEKI_URL})")
    parser.add_argument("--dataset",   default=FUSEKI_DATASET, help=f"Fuseki dataset name (default: {FUSEKI_DATASET})")
    args = parser.parse_args()

    if not args.load_only:
        # --- Load inputs ---
        if not FACTS_IN.exists():
            print(f"ERROR: {FACTS_IN} not found. Run etl/clean.py first.", file=sys.stderr)
            sys.exit(1)

        print(f"Reading {FACTS_IN.name} ...")
        df = pd.read_csv(FACTS_IN)
        print(f"  {len(df):,} observations")

        print(f"Reading {BL_LOOKUP.name} ...")
        bl_df = pd.read_csv(BL_LOOKUP)

        # --- Generate Turtle ---
        print("Generating Turtle RDF ...")
        ttl = build_turtle(df, bl_df)

        TTL_OUT.write_text(ttl, encoding="utf-8")
        triple_count = ttl.count(" .\n")
        print(f"  Written: {TTL_OUT.name}  ({TTL_OUT.stat().st_size / 1024:.0f} KB, ~{triple_count:,} triples)")

    if args.ttl_only:
        print("--ttl-only flag set, skipping Fuseki load.")
        return

    # --- Load into Fuseki ---
    print(f"\nChecking Fuseki at {args.fuseki} ...")
    if not check_fuseki_running(args.fuseki):
        print(
            f"\n  Fuseki is NOT running at {args.fuseki}.\n"
            f"  Start it with:\n"
            f"    cd fuseki && java -jar fuseki-server.jar --update --mem /{args.dataset}\n"
            f"\n  Or run with --ttl-only to just generate the Turtle file.",
            file=sys.stderr,
        )
        sys.exit(1)

    print(f"  Fuseki is running. Loading dataset '{args.dataset}' ...")
    load_into_fuseki(TTL_OUT, args.fuseki, args.dataset)
    print("\nETL complete. KG is available at:")
    print(f"  SPARQL endpoint:  {args.fuseki}/{args.dataset}/sparql")
    print(f"  Fuseki UI:        {args.fuseki}")


if __name__ == "__main__":
    main()
