"""
KG Evolution — TourismKG Austria  (LO8)
=========================================
Incrementally updates the Knowledge Graph with a new month's data from
Statistik Austria without rebuilding the entire KG from scratch.

Pipeline per update:
  1.  Validate new CSV (same 4 checks as etl/clean.py)
  2.  INSERT new Observation triples into Fuseki
  3.  DELETE old derived facts for affected regions  (DELETE WHERE)
  4.  Re-run rules for ALL regions (cheap: only 9 regions)
  5.  INSERT fresh derived triples
  6.  Print change log

Input CSV format (same as kg_facts_clean.csv):
  bundesland_code, bundesland, year, month, arrivals, overnight_stays

Example usage:
  # Add January 2024 data (demo)
  python evolution/update_kg.py --csv evolution/sample_jan2024.csv

  # Dry run (no Fuseki writes)
  python evolution/update_kg.py --csv path/to/new_month.csv --dry-run

  # Specify Fuseki URL
  python evolution/update_kg.py --csv new.csv --fuseki http://localhost:3030
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rules.rule_engine import run_all_rules, BED_CAPACITY

FACTS_CLEAN  = ROOT / "data" / "processed" / "kg_facts_clean.csv"
FUSEKI_URL   = "http://localhost:3030"
DATASET      = "tourism"

TKG  = "http://tourismkg.at/ontology#"
DATA = "http://tourismkg.at/data#"
XSD  = "http://www.w3.org/2001/XMLSchema#"

PREFIXES = f"""PREFIX tkg:  <{TKG}>
PREFIX data: <{DATA}>
PREFIX xsd:  <{XSD}>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
"""

DERIVED_PROPS = [
    "isSeasonalRegion", "hasPeakSeason",
    "isGrowthHotspot",  "hasCapacityPressure", "hasBedCapacity",
]

NUTS_MAP = {
    "W96-1":"AT11","W96-2":"AT21","W96-3":"AT12","W96-4":"AT31",
    "W96-5":"AT32","W96-6":"AT22","W96-7":"AT33","W96-8":"AT34","W96-9":"AT13",
}


# ── Validation ────────────────────────────────────────────────────────────────

class ValidationError(Exception):
    pass


def validate_new_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Run the same 4 quality checks as etl/clean.py, adapted for an incremental
    batch (any number of regions × months, e.g. just 9 rows for one month).
    """
    log: list[str] = []
    errors: list[str] = []

    def ok(msg):
        line = f"  [PASS] {msg}"; log.append(line); print(line)

    def fail(msg):
        line = f"  [FAIL] {msg}"; log.append(line); errors.append(msg)
        print(line, file=sys.stderr)

    def info(msg):
        line = f"         {msg}"; log.append(line); print(line)

    # CHECK 1 — Duplicate keys
    key_cols = ["bundesland_code", "year", "month"]
    dups = df.duplicated(subset=key_cols, keep=False).sum()
    if dups == 0:
        ok(f"No duplicate keys ({len(df)} rows)")
    else:
        fail(f"{dups} duplicate keys found")
        df = df.drop_duplicates(subset=key_cols, keep="first")

    # CHECK 2 — Negative values
    for col in ["arrivals", "overnight_stays"]:
        n_neg = (df[col] < 0).sum()
        if n_neg == 0:
            ok(f"No negative values in '{col}'")
        else:
            fail(f"{n_neg} negative values in '{col}'")
            df = df[df[col] >= 0].copy()

    # CHECK 3 — Code format
    invalid = df[~df["bundesland_code"].str.match(r"^W96-[1-9]$", na=False)]
    if invalid.empty:
        ok("All bundesland_code values match W96-[1-9]")
    else:
        fail(f"{len(invalid)} rows with invalid bundesland_code")
        info(str(invalid["bundesland_code"].unique()))

    # CHECK 4 — Types
    for col in ["arrivals", "overnight_stays"]:
        if pd.api.types.is_numeric_dtype(df[col]):
            ok(f"'{col}' is numeric")
        else:
            fail(f"'{col}' is not numeric — coercing")
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)

    if errors:
        raise ValidationError(
            f"Validation failed with {len(errors)} error(s): {'; '.join(errors)}"
        )
    return df


# ── IRI helpers ────────────────────────────────────────────────────────────────

def region_iri(code: str) -> str:
    return f"data:region_{code.lower().replace('-', '')}"


def obs_iri(code: str, year: int, month: int) -> str:
    return f"data:obs_{code.lower().replace('-', '')}_{year}_{month:02d}"


# ── Check which observations already exist in Fuseki ─────────────────────────

def existing_obs_keys(fuseki: str, dataset: str) -> set[tuple[str, int, int]]:
    """Return set of (bundesland_code, year, month) triples already in KG."""
    query = PREFIXES + """
SELECT ?code ?year ?month WHERE {
  ?obs a tkg:Observation ;
       tkg:forRegion ?r ;
       tkg:inYear    ?year ;
       tkg:inMonth   ?month .
  ?r tkg:bundeslandCode ?code .
}
"""
    try:
        resp = requests.get(
            f"{fuseki}/{dataset}/sparql",
            params={"query": query},
            headers={"Accept": "application/sparql-results+json"},
            timeout=10,
        )
        resp.raise_for_status()
        existing = set()
        for b in resp.json()["results"]["bindings"]:
            existing.add((b["code"]["value"], int(b["year"]["value"]), int(b["month"]["value"])))
        return existing
    except Exception as exc:
        print(f"  [WARN] Could not query existing obs: {exc}")
        return set()


# ── Build INSERT query for new observations ────────────────────────────────────

def build_obs_insert(df: pd.DataFrame) -> str:
    lines: list[str] = []
    for _, row in df.iterrows():
        code   = row["bundesland_code"]
        label  = str(row.get("bundesland", code)).split("<")[0].strip()
        nuts   = NUTS_MAP.get(code, "")
        year   = int(row["year"])
        month  = int(row["month"])
        arr    = int(row["arrivals"])
        stays  = int(row["overnight_stays"])
        r_iri  = region_iri(code)
        o_iri  = obs_iri(code, year, month)

        lines += [
            f'  {r_iri} a tkg:Region ;',
            f'    rdfs:label "{label}"^^xsd:string ;',
            f'    tkg:nutsCode "{nuts}"^^xsd:string ;',
            f'    tkg:bundeslandCode "{code}"^^xsd:string .',
            f'  {o_iri} a tkg:Observation ;',
            f'    tkg:forRegion {r_iri} ;',
            f'    tkg:inYear "{year}"^^xsd:integer ;',
            f'    tkg:inMonth "{month}"^^xsd:integer ;',
            f'    tkg:hasArrivals "{arr}"^^xsd:integer ;',
            f'    tkg:hasOvernightStays "{stays}"^^xsd:integer .',
        ]
    return PREFIXES + "\nINSERT DATA {\n" + "\n".join(lines) + "\n}"


# ── Delete and re-insert derived facts ────────────────────────────────────────

def delete_derived_for_regions(
    fuseki: str, dataset: str, region_codes: list[str]
) -> int:
    """
    Delete all derived properties for the affected regions.
    Uses DELETE WHERE — no blank nodes, no graph surgery.
    Returns number of deleted triples (estimated).
    """
    deleted = 0
    for code in region_codes:
        iri = region_iri(code)
        for prop in DERIVED_PROPS:
            q = PREFIXES + f"DELETE WHERE {{ {iri} tkg:{prop} ?v . }}"
            resp = requests.post(
                f"{fuseki}/{dataset}/update",
                data={"update": q},
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=10,
            )
            if resp.status_code in (200, 204):
                deleted += 1  # approximate count
    return deleted


def rerun_rules(
    fuseki: str, dataset: str, dry_run: bool = False
) -> tuple[list, int]:
    """
    Load full kg_facts_clean.csv (base) from disk, merge new data in-memory,
    re-run the rule engine, and INSERT derived triples.

    Returns (rule_results, n_derived_triples_inserted).
    """
    df = pd.read_csv(FACTS_CLEAN)
    results = run_all_rules(df)

    # Build SPARQL INSERT
    triples: list[str] = []
    for r in results:
        iri  = region_iri(r.region_code)
        prop = r.rdf_property
        if r.value in ("true", "false"):
            obj = f'"{r.value}"^^xsd:boolean'
        else:
            obj = f'"{r.value}"^^xsd:string'
        triples.append(f"  {iri} {prop} {obj} .")

    # Bed capacity
    for code, beds in BED_CAPACITY.items():
        triples.append(f'  {region_iri(code)} tkg:hasBedCapacity "{beds}"^^xsd:integer .')

    insert_q = PREFIXES + "\nINSERT DATA {\n" + "\n".join(triples) + "\n}"

    if dry_run:
        print("\n── Derived triples INSERT (dry run) ──")
        print(insert_q[:800] + "\n  …")
        return results, len(triples)

    resp = requests.post(
        f"{fuseki}/{dataset}/update",
        data={"update": insert_q},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=15,
    )
    if resp.status_code not in (200, 204):
        print(f"  [ERROR] INSERT failed {resp.status_code}: {resp.text[:200]}")
    return results, len(triples)


# ── Count triples in Fuseki ────────────────────────────────────────────────────

def count_triples(fuseki: str, dataset: str) -> int:
    q = "SELECT (COUNT(*) AS ?n) WHERE { ?s ?p ?o . }"
    try:
        r = requests.get(
            f"{fuseki}/{dataset}/sparql",
            params={"query": q},
            headers={"Accept": "application/sparql-results+json"},
            timeout=10,
        )
        return int(r.json()["results"]["bindings"][0]["n"]["value"])
    except Exception:
        return -1


def count_derived(fuseki: str, dataset: str) -> int:
    q = PREFIXES + """
SELECT (COUNT(*) AS ?n) WHERE {
  ?s ?p ?o .
  FILTER(?p IN (tkg:isSeasonalRegion, tkg:hasPeakSeason,
                tkg:isGrowthHotspot, tkg:hasCapacityPressure))
}"""
    try:
        r = requests.get(
            f"{fuseki}/{dataset}/sparql",
            params={"query": q},
            headers={"Accept": "application/sparql-results+json"},
            timeout=10,
        )
        return int(r.json()["results"]["bindings"][0]["n"]["value"])
    except Exception:
        return -1


# ── Fuseki health check ────────────────────────────────────────────────────────

def fuseki_alive(url: str) -> bool:
    try:
        return requests.get(f"{url}/$/ping", timeout=3).status_code == 200
    except Exception:
        return False


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Incrementally update TourismKG Austria with new month data."
    )
    parser.add_argument(
        "--csv", required=True,
        help="Path to new-month CSV (columns: bundesland_code, bundesland, "
             "year, month, arrivals, overnight_stays)",
    )
    parser.add_argument("--fuseki",  default=FUSEKI_URL)
    parser.add_argument("--dataset", default=DATASET)
    parser.add_argument("--dry-run", action="store_true",
                        help="Validate + build SPARQL but do not write to Fuseki")
    args = parser.parse_args()

    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print("=" * 65)
    print(f"TourismKG Austria — KG Evolution  ({ts})")
    print("=" * 65)

    # ── 1. Load & validate ────────────────────────────────────────────────
    csv_path = Path(args.csv)
    if not csv_path.exists():
        print(f"[ERROR] File not found: {csv_path}", file=sys.stderr)
        sys.exit(1)

    print(f"\nLoading {csv_path.name} …")
    new_df = pd.read_csv(csv_path)
    print(f"  {len(new_df)} rows  ·  "
          f"year={new_df['year'].iloc[0]}  month={new_df['month'].iloc[0]}")

    print("\nStep 1 — Validation:")
    try:
        new_df = validate_new_data(new_df)
    except ValidationError as exc:
        print(f"\n[ERROR] {exc}", file=sys.stderr)
        sys.exit(1)

    affected_regions = sorted(new_df["bundesland_code"].unique().tolist())
    year  = int(new_df["year"].iloc[0])
    month = int(new_df["month"].iloc[0])
    print(f"  New data: {year}-{month:02d}  ·  regions: {len(affected_regions)}")

    if args.dry_run:
        print("\n[DRY RUN] Would insert the following observation triples:")
        insert_q = build_obs_insert(new_df)
        print(insert_q[:800] + "\n  …")
        rerun_rules(args.fuseki, args.dataset, dry_run=True)
        print("\nDry run complete — no changes made to Fuseki.")
        return

    # ── 2. Check Fuseki ────────────────────────────────────────────────────
    if not fuseki_alive(args.fuseki):
        print(f"\n[ERROR] Fuseki not running at {args.fuseki}.\n"
              "  Start with: bash fuseki/start_fuseki.sh", file=sys.stderr)
        sys.exit(1)

    n_before = count_triples(args.fuseki, args.dataset)
    derived_before = count_derived(args.fuseki, args.dataset)
    print(f"\nKG before update:  {n_before:,} total triples  ·  "
          f"{derived_before} derived triples")

    # ── 3. Check for already-existing observations ────────────────────────
    existing = existing_obs_keys(args.fuseki, args.dataset)
    already = [(c, y, m) for _, row in new_df.iterrows()
               if (c := row["bundesland_code"],
                   y := int(row["year"]),
                   m := int(row["month"]))[0]  # trick to unpack
               and (row["bundesland_code"], int(row["year"]), int(row["month"])) in existing]
    # simpler:
    already = [
        (row["bundesland_code"], int(row["year"]), int(row["month"]))
        for _, row in new_df.iterrows()
        if (row["bundesland_code"], int(row["year"]), int(row["month"])) in existing
    ]
    if already:
        print(f"\n  [WARN] {len(already)} observation(s) already exist in KG "
              f"— will overwrite.")
        # Delete old observation triples for these (year, month)
        for code, yr, mo in already:
            iri = obs_iri(code, yr, mo)
            del_q = PREFIXES + f"DELETE WHERE {{ {iri} ?p ?o . }}"
            requests.post(
                f"{args.fuseki}/{args.dataset}/update",
                data={"update": del_q},
                timeout=10,
            )

    # ── 4. INSERT new observations ─────────────────────────────────────────
    print("\nStep 2 — Inserting new observation triples:")
    obs_insert = build_obs_insert(new_df)
    resp = requests.post(
        f"{args.fuseki}/{args.dataset}/update",
        data={"update": obs_insert},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=15,
    )
    if resp.status_code not in (200, 204):
        print(f"  [ERROR] {resp.status_code}: {resp.text[:200]}", file=sys.stderr)
        sys.exit(1)

    n_obs_added = len(new_df) * 6   # ~6 triples per observation
    print(f"  Inserted ~{n_obs_added} triples  "
          f"({len(new_df)} observations × ~6 properties)")

    # ── 5. DELETE old derived facts ────────────────────────────────────────
    print("\nStep 3 — Removing old derived facts for affected regions:")
    n_del = delete_derived_for_regions(args.fuseki, args.dataset, affected_regions)
    print(f"  Cleared derived properties for {len(affected_regions)} region(s)")

    # ── 6. Re-run rules ────────────────────────────────────────────────────
    # Merge new data into facts_clean so rules see the latest full picture
    print("\nStep 4 — Re-running rules on updated dataset …")

    base_df = pd.read_csv(FACTS_CLEAN)
    # Remove any existing rows for this year/month (they'll be replaced by new_df)
    base_df = base_df[
        ~((base_df["year"] == year) & (base_df["month"] == month))
    ].copy()
    merged_df = pd.concat([base_df, new_df], ignore_index=True)

    from rules.rule_engine import run_all_rules, BED_CAPACITY, RuleResult
    results = run_all_rules(merged_df)

    from collections import Counter
    rule_counts = Counter(r.rule_name for r in results)
    prev_results = run_all_rules(base_df)
    prev_counts  = Counter(r.rule_name for r in prev_results)

    # Build INSERT for fresh derived triples
    triples: list[str] = []
    for r in results:
        iri  = region_iri(r.region_code)
        prop = r.rdf_property
        val  = f'"{r.value}"^^xsd:{"boolean" if r.value in ("true","false") else "string"}'
        triples.append(f"  {iri} {prop} {val} .")
    for code, beds in BED_CAPACITY.items():
        triples.append(
            f'  {region_iri(code)} tkg:hasBedCapacity "{beds}"^^xsd:integer .'
        )

    insert_q = PREFIXES + "\nINSERT DATA {\n" + "\n".join(triples) + "\n}"
    resp = requests.post(
        f"{args.fuseki}/{args.dataset}/update",
        data={"update": insert_q},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=15,
    )
    if resp.status_code not in (200, 204):
        print(f"  [ERROR] INSERT derived failed: {resp.text[:200]}", file=sys.stderr)

    # ── 7. Change log ──────────────────────────────────────────────────────
    n_after  = count_triples(args.fuseki, args.dataset)
    derived_after = count_derived(args.fuseki, args.dataset)

    print(f"\n{'=' * 65}")
    print("UPDATE COMPLETE — Change log")
    print(f"{'=' * 65}")
    print(f"  Timestamp        : {ts}")
    print(f"  New data         : {year}-{month:02d}  ({len(new_df)} rows)")
    print(f"  Triples before   : {n_before:,}")
    print(f"  Triples after    : {n_after:,}")
    print(f"  Delta            : {n_after - n_before:+,}")
    print(f"  Derived before   : {derived_before}")
    print(f"  Derived after    : {derived_after}")
    print()

    # Detect rule changes
    all_rules = sorted(set(rule_counts) | set(prev_counts))
    changes_found = False
    for rule in all_rules:
        old_regions = {r.region_code for r in prev_results if r.rule_name == rule}
        new_regions = {r.region_code for r in results     if r.rule_name == rule}
        gained = new_regions - old_regions
        lost   = old_regions - new_regions
        if gained or lost:
            changes_found = True
            print(f"  Rule change [{rule}]:")
            for code in gained:
                lbl = next((r.region_label for r in results if r.region_code == code), code)
                print(f"    + {lbl}  gained  ({rule})")
            for code in lost:
                lbl = next((r.region_label for r in prev_results if r.region_code == code), code)
                print(f"    - {lbl}  lost    ({rule})")

    if not changes_found:
        print("  No rule label changes — derived facts stable.")

    print(f"\nDone. KG now contains {n_after:,} triples.")


if __name__ == "__main__":
    main()
