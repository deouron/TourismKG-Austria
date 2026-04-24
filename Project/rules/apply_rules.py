"""
Apply Rules — load data, run all rules, INSERT derived triples into Fuseki
==========================================================================
Usage:
    python rules/apply_rules.py                # run rules + load into Fuseki
    python rules/apply_rules.py --dry-run      # print SPARQL, skip upload
"""

import argparse
import sys
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rules.rule_engine import run_all_rules, BED_CAPACITY, RuleResult

FACTS_CSV      = ROOT / "data" / "processed" / "kg_facts_clean.csv"
FUSEKI_URL     = "http://localhost:3030"
DATASET        = "tourism"
TKG            = "http://tourismkg.at/ontology#"
DATA           = "http://tourismkg.at/data#"
XSD            = "http://www.w3.org/2001/XMLSchema#"

PREFIXES = f"""
PREFIX tkg:  <{TKG}>
PREFIX data: <{DATA}>
PREFIX xsd:  <{XSD}>
"""


# ── IRI helpers ──────────────────────────────────────────────────────────────

def region_iri(code: str) -> str:
    return f"data:region_{code.lower().replace('-', '')}"


# ── Build SPARQL INSERT DATA ─────────────────────────────────────────────────

def results_to_sparql_insert(results: list[RuleResult]) -> str:
    triples = []
    for r in results:
        iri = region_iri(r.region_code)
        prop = r.rdf_property  # already prefixed as tkg:xxx
        if r.value in ("true", "false"):
            obj = f'"{r.value}"^^xsd:boolean'
        else:
            obj = f'"{r.value}"^^xsd:string'
        triples.append(f"  {iri} {prop} {obj} .")

    return PREFIXES + "\nINSERT DATA {\n" + "\n".join(triples) + "\n}"


def bed_capacity_insert() -> str:
    """Insert bed capacity triples so CapacityPressure rule is transparent."""
    triples = []
    for code, beds in BED_CAPACITY.items():
        iri = region_iri(code)
        triples.append(f'  {iri} tkg:hasBedCapacity "{beds}"^^xsd:integer .')
    return PREFIXES + "\nINSERT DATA {\n" + "\n".join(triples) + "\n}"


# ── Fuseki helpers ────────────────────────────────────────────────────────────

def fuseki_alive(url: str) -> bool:
    try:
        return requests.get(f"{url}/$/ping", timeout=3).status_code == 200
    except Exception:
        return False


def sparql_update(url: str, dataset: str, query: str) -> None:
    resp = requests.post(
        f"{url}/{dataset}/update",
        data={"update": query},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    if resp.status_code not in (200, 204):
        print(f"  ERROR {resp.status_code}: {resp.text[:300]}", file=sys.stderr)
        sys.exit(1)


def count_derived(url: str, dataset: str) -> int:
    derived_props = [
        "tkg:isSeasonalRegion", "tkg:hasPeakSeason",
        "tkg:isGrowthHotspot", "tkg:hasCapacityPressure",
    ]
    filter_clause = " || ".join(f"?p = {p}" for p in derived_props)
    query = PREFIXES + f"""
SELECT (COUNT(*) AS ?n) WHERE {{
  ?s ?p ?o .
  FILTER({filter_clause})
}}"""
    resp = requests.get(
        f"{url}/{dataset}/sparql",
        params={"query": query},
        headers={"Accept": "application/sparql-results+json"},
    )
    return int(resp.json()["results"]["bindings"][0]["n"]["value"])


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true",
                        help="Print SPARQL INSERT without uploading")
    parser.add_argument("--fuseki", default=FUSEKI_URL)
    parser.add_argument("--dataset", default=DATASET)
    args = parser.parse_args()

    print(f"Reading {FACTS_CSV.name} ...")
    df = pd.read_csv(FACTS_CSV)
    print(f"  {len(df):,} observations, {df['bundesland_code'].nunique()} regions")

    print("\nRunning rules ...")
    results = run_all_rules(df)

    # Summary table
    from collections import Counter
    counts = Counter(r.rule_name for r in results)
    print(f"  {'Rule':<20} {'Fired':>6}  {'Regions'}")
    for rule_name, n in sorted(counts.items()):
        regions = [r.region_label for r in results if r.rule_name == rule_name]
        # strip <ATxx>
        import re
        clean = [re.sub(r"\s*<[^>]+>", "", lbl) for lbl in regions]
        print(f"  {rule_name:<20} {n:>6}  {', '.join(clean)}")
    print(f"  {'TOTAL':<20} {len(results):>6}")

    # Build SPARQL
    insert_q = results_to_sparql_insert(results)
    beds_q   = bed_capacity_insert()

    if args.dry_run:
        print("\n── Bed capacity INSERT ──")
        print(beds_q)
        print("\n── Derived triples INSERT ──")
        print(insert_q)
        return

    # Upload
    if not fuseki_alive(args.fuseki):
        print(f"\nFuseki not running at {args.fuseki}. Start with: bash fuseki/start_fuseki.sh",
              file=sys.stderr)
        sys.exit(1)

    print(f"\nUploading to Fuseki ({args.fuseki}/{args.dataset}) ...")

    # Clear old derived triples
    clear_q = PREFIXES + """
DELETE WHERE {
  ?r tkg:isSeasonalRegion ?v1 .
}
"""
    for prop in ["isSeasonalRegion","hasPeakSeason","isGrowthHotspot",
                 "hasCapacityPressure","hasBedCapacity"]:
        sparql_update(args.fuseki, args.dataset, PREFIXES + f"""
DELETE WHERE {{ ?r tkg:{prop} ?v . }}""")

    sparql_update(args.fuseki, args.dataset, beds_q)
    sparql_update(args.fuseki, args.dataset, insert_q)

    n = count_derived(args.fuseki, args.dataset)
    print(f"  Derived triples in KG: {n}")
    print("\nDone. Run 'python rules/explain.py' to see explanation traces.")


if __name__ == "__main__":
    main()
