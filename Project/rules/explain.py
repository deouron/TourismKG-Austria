"""
Explanation Traces — TourismKG Austria
=======================================
For every derived fact in the KG, prints a structured explanation:

  Region:     Tyrol (AT33)
  Rule:       WinterPeak
  Evidence:   winter total = 164,803,812 nights | summer total = 138,487,266 nights
              winter/summer ratio = 1.190
  Threshold:  sum(Dec+Jan+Feb) / sum(Jun+Jul+Aug) > 1.0
  Conclusion: tkg:hasPeakSeason "winter" → DERIVED

Usage:
    python rules/explain.py                        # print + save to docs/
    python rules/explain.py --region Tyrol         # filter one region
    python rules/explain.py --rule WinterPeak      # filter one rule
"""

import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rules.rule_engine import (
    run_all_rules, RuleResult,
    THRESHOLD_SEASONAL_SHARE, THRESHOLD_GROWTH_YOY,
    THRESHOLD_GROWTH_CONSEC, THRESHOLD_CAPACITY_RATIO,
)

FACTS_CSV = ROOT / "data" / "processed" / "kg_facts_clean.csv"
OUT_TXT   = ROOT / "docs" / "explanation_traces.txt"
OUT_JSON  = ROOT / "docs" / "explanation_traces.json"

MONTH_NAMES = {
    1:"January", 2:"February", 3:"March", 4:"April",
    5:"May", 6:"June", 7:"July", 8:"August",
    9:"September", 10:"October", 11:"November", 12:"December",
}


def clean_label(label: str) -> str:
    return re.sub(r"\s*<[^>]+>", "", label).strip()


def nuts_from_code(code: str) -> str:
    mapping = {
        "W96-1":"AT11","W96-2":"AT21","W96-3":"AT12","W96-4":"AT31",
        "W96-5":"AT32","W96-6":"AT22","W96-7":"AT33","W96-8":"AT34","W96-9":"AT13",
    }
    return mapping.get(code, "?")


def format_trace(r: RuleResult, df: pd.DataFrame) -> str:
    label   = clean_label(r.region_label)
    nuts    = nuts_from_code(r.region_code)
    ev      = r.evidence
    lines   = []

    lines.append("─" * 62)
    lines.append(f"  Region:     {label} ({nuts})")
    lines.append(f"  Rule:       {r.rule_name}")

    # ── per-rule evidence detail ─────────────────────────────────────────────
    if r.rule_name == "SeasonalRegion":
        share_pct = ev["avg_peak_month_share"] * 100
        # find the actual peak month per year
        sub = df[df["bundesland_code"] == r.region_code]
        annual = sub.groupby("year")["overnight_stays"].sum()
        peak_rows = sub.loc[sub.groupby("year")["overnight_stays"].idxmax()]
        ex = peak_rows.sort_values("year").tail(3)
        lines.append(f"  Evidence:   avg peak-month share = {share_pct:.1f}% "
                     f"(over {ev['years_analysed']} years)")
        lines.append("              Recent examples:")
        for _, row in ex.iterrows():
            ann = int(annual.loc[row["year"]])
            pct = row["overnight_stays"] / ann * 100
            lines.append(f"                {int(row['year'])} — "
                         f"{MONTH_NAMES[int(row['month'])]} = "
                         f"{int(row['overnight_stays']):,} nights "
                         f"({pct:.1f}% of {ann:,} annual)")

    elif r.rule_name in ("WinterPeak", "SummerPeak"):
        if r.rule_name == "WinterPeak":
            lines.append(f"  Evidence:   winter (Dec+Jan+Feb) = {ev['winter_total']:,} nights")
            lines.append(f"              summer (Jun+Jul+Aug) = {ev['summer_total']:,} nights")
            lines.append(f"              winter/summer ratio  = {ev['winter_summer_ratio']:.3f}")
        else:
            lines.append(f"  Evidence:   summer (Jun+Jul+Aug) = {ev['summer_total']:,} nights")
            lines.append(f"              winter (Dec+Jan+Feb) = {ev['winter_total']:,} nights")
            lines.append(f"              summer/winter ratio  = {ev['summer_winter_ratio']:.3f}")
        # show actual peak month from latest full year
        sub = df[(df["bundesland_code"] == r.region_code) & (df["year"] == df["year"].max())]
        if not sub.empty:
            peak = sub.loc[sub["overnight_stays"].idxmax()]
            lines.append(f"              peak month in {int(df['year'].max())}: "
                         f"{MONTH_NAMES[int(peak['month'])]} "
                         f"= {int(peak['overnight_stays']):,} nights")

    elif r.rule_name == "GrowthHotspot":
        lines.append(f"  Evidence:   {ev['consecutive_growth_years']} consecutive years "
                     f"with YoY > {ev['threshold_pct']:.0f}%:")
        for entry in ev["best_run"]:
            lines.append(f"                {entry['year']} — YoY = +{entry['yoy_pct']:.1f}%")

    elif r.rule_name == "CapacityPressure":
        lines.append(f"  Evidence:   peak month = {ev['peak_month']}")
        lines.append(f"              avg peak-month nights = {ev['avg_peak_nights']:,}")
        lines.append(f"              bed capacity          = {ev['bed_capacity']:,}")
        lines.append(f"              nights / bed          = {ev['nights_per_bed']:.1f}")

    lines.append(f"  Threshold:  {r.threshold}")
    lines.append(f"  Conclusion: {r.rdf_property} \"{r.value}\" → DERIVED")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--region", help="Filter by region name substring")
    parser.add_argument("--rule",   help="Filter by rule name")
    args = parser.parse_args()

    print(f"Loading {FACTS_CSV.name} ...")
    df = pd.read_csv(FACTS_CSV)

    print("Running rules ...")
    results = run_all_rules(df)

    # Filters
    if args.region:
        results = [r for r in results if args.region.lower() in r.region_label.lower()]
    if args.rule:
        results = [r for r in results if r.rule_name.lower() == args.rule.lower()]

    if not results:
        print("No results match the filter.")
        return

    header = (
        "TourismKG Austria — Explanation Traces\n"
        "Generated from: kg_facts_clean.csv (2010–2024)\n"
        f"Total derived facts: {len(results)}\n"
    )
    print("\n" + header)

    trace_lines = [header]
    trace_json  = []

    for r in results:
        trace = format_trace(r, df)
        print(trace)
        trace_lines.append(trace)
        trace_json.append({
            "region_code":  r.region_code,
            "region_label": clean_label(r.region_label),
            "nuts":         nuts_from_code(r.region_code),
            "rule":         r.rule_name,
            "property":     r.rdf_property,
            "value":        r.value,
            "evidence":     r.evidence,
            "threshold":    r.threshold,
        })

    # Save text
    OUT_TXT.write_text("\n".join(trace_lines), encoding="utf-8")
    print(f"\nSaved text traces → {OUT_TXT}")

    # Save JSON (for service/API)
    OUT_JSON.write_text(json.dumps(trace_json, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved JSON traces → {OUT_JSON}")

    # Summary
    from collections import Counter
    print(f"\n{'Rule':<22} {'Count':>5}")
    print("─" * 28)
    for rule, n in sorted(Counter(r.rule_name for r in results).items()):
        print(f"  {rule:<20} {n:>5}")
    print(f"  {'TOTAL':<20} {len(results):>5}")


if __name__ == "__main__":
    main()
