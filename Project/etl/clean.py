"""
ETL Step 1 — Data Cleaning and Quality Validation
==================================================
Input:  data/processed/kg_facts_2010_2024.csv
Output: data/processed/kg_facts_clean.csv
        data/processed/validation_report.txt

Runs 4 quality checks:
  1. Duplicate keys (bundesland_code × year × month)
  2. Negative numeric values (arrivals, overnight_stays)
  3. Completeness — all 9 × 15 × 12 region/year/month combinations present
  4. Type consistency — numeric columns are integers, codes are strings
"""

import sys
import textwrap
from datetime import datetime
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
FACTS_IN  = ROOT / "data" / "processed" / "kg_facts_2010_2024.csv"
FACTS_OUT = ROOT / "data" / "processed" / "kg_facts_clean.csv"
REPORT    = ROOT / "data" / "processed" / "validation_report.txt"
BL_LOOKUP = ROOT / "data" / "processed" / "bundesland_lookup.csv"

EXPECTED_REGIONS = 9
EXPECTED_YEARS   = list(range(2010, 2025))   # 2010–2024 inclusive
EXPECTED_MONTHS  = list(range(1, 13))         # 1–12


# ---------------------------------------------------------------------------
# Report helpers
# ---------------------------------------------------------------------------
class Report:
    def __init__(self):
        self.lines: list[str] = []
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def section(self, title: str):
        separator = "=" * 60
        self.lines += ["", separator, f"  {title}", separator]

    def ok(self, msg: str):
        line = f"  [PASS]  {msg}"
        self.lines.append(line)
        print(line)

    def fail(self, msg: str):
        line = f"  [FAIL]  {msg}"
        self.lines.append(line)
        self.errors.append(msg)
        print(line, file=sys.stderr)

    def warn(self, msg: str):
        line = f"  [WARN]  {msg}"
        self.lines.append(line)
        self.warnings.append(msg)
        print(line)

    def info(self, msg: str):
        line = f"          {msg}"
        self.lines.append(line)
        print(line)

    def save(self, path: Path):
        header = textwrap.dedent(f"""\
            TourismKG Austria — ETL Validation Report
            Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
            Input:     {FACTS_IN}
            """)
        summary_lines = [
            "",
            "=" * 60,
            "  SUMMARY",
            "=" * 60,
            f"  Errors:   {len(self.errors)}",
            f"  Warnings: {len(self.warnings)}",
            f"  Status:   {'CLEAN — ready for KG load' if not self.errors else 'FAILED — fix errors before loading'}",
        ]
        full = header + "\n".join(self.lines + summary_lines)
        path.write_text(full, encoding="utf-8")
        print(f"\nReport saved → {path}")


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------
def check_duplicates(df: pd.DataFrame, report: Report) -> pd.DataFrame:
    report.section("CHECK 1 — Duplicate keys (bundesland_code × year × month)")
    key_cols = ["bundesland_code", "year", "month"]
    mask = df.duplicated(subset=key_cols, keep=False)
    n = mask.sum()
    if n == 0:
        report.ok(f"No duplicate keys found ({len(df):,} rows total)")
    else:
        report.fail(f"{n} duplicate rows detected")
        examples = df[mask].head(5)[key_cols + ["arrivals", "overnight_stays"]]
        for _, row in examples.iterrows():
            report.info(str(row.to_dict()))
        df = df.drop_duplicates(subset=key_cols, keep="first")
        report.info(f"Duplicates removed — {len(df):,} rows remain")
    return df


def check_negatives(df: pd.DataFrame, report: Report) -> pd.DataFrame:
    report.section("CHECK 2 — Negative numeric values")
    for col in ["arrivals", "overnight_stays"]:
        mask = df[col] < 0
        n = mask.sum()
        if n == 0:
            report.ok(f"No negative values in '{col}'")
        else:
            report.fail(f"{n} negative values in '{col}'")
            for _, row in df[mask].head(3).iterrows():
                report.info(
                    f"  {row['bundesland']}  {row['year']}-{row['month']:02d}"
                    f"  {col}={row[col]}"
                )
            df = df[~mask].copy()
            report.info(f"Rows with negative '{col}' removed")
    return df


def check_completeness(df: pd.DataFrame, report: Report) -> None:
    report.section("CHECK 3 — Completeness (all region × year × month combinations)")
    bl_actual = sorted(df["bundesland_code"].unique())

    # Expected number of unique Bundesländer
    n_regions = len(bl_actual)
    if n_regions == EXPECTED_REGIONS:
        report.ok(f"All {EXPECTED_REGIONS} Bundesländer present: {', '.join(bl_actual)}")
    else:
        report.warn(f"Expected {EXPECTED_REGIONS} Bundesländer, found {n_regions}: {bl_actual}")

    # Check every (region, year, month) combination
    missing = []
    for bl in bl_actual:
        sub = df[df["bundesland_code"] == bl]
        present = set(zip(sub["year"], sub["month"]))
        for yr in EXPECTED_YEARS:
            for mo in EXPECTED_MONTHS:
                if (yr, mo) not in present:
                    missing.append((bl, yr, mo))

    expected_total = n_regions * len(EXPECTED_YEARS) * len(EXPECTED_MONTHS)
    report.info(f"Expected combinations: {expected_total:,}  |  Actual rows: {len(df):,}")

    if not missing:
        report.ok("No missing region × year × month combinations")
    else:
        report.warn(f"{len(missing)} missing combinations (shown first 10):")
        for bl, yr, mo in missing[:10]:
            report.info(f"  {bl}  {yr}-{mo:02d}")


def check_types(df: pd.DataFrame, report: Report) -> pd.DataFrame:
    report.section("CHECK 4 — Type consistency")
    issues = 0

    # bundesland_code must be string matching pattern W96-[1-9]
    invalid_codes = df[~df["bundesland_code"].str.match(r"^W96-[1-9]$", na=False)]
    if invalid_codes.empty:
        report.ok("All bundesland_code values match expected pattern W96-[1-9]")
    else:
        report.fail(f"{len(invalid_codes)} rows with invalid bundesland_code")
        report.info(str(invalid_codes["bundesland_code"].unique()))
        issues += 1

    # year must be integer in [2010, 2024]
    if not pd.api.types.is_integer_dtype(df["year"]):
        report.fail("'year' column is not integer dtype")
        issues += 1
    else:
        out_of_range = df[(df["year"] < 2010) | (df["year"] > 2024)]
        if out_of_range.empty:
            report.ok(f"'year' is integer, range [{df['year'].min()}–{df['year'].max()}]")
        else:
            report.warn(f"{len(out_of_range)} rows with year outside 2010–2024")

    # month must be integer in [1, 12]
    if not pd.api.types.is_integer_dtype(df["month"]):
        report.fail("'month' column is not integer dtype")
        issues += 1
    else:
        bad_months = df[(df["month"] < 1) | (df["month"] > 12)]
        if bad_months.empty:
            report.ok(f"'month' is integer, range [{df['month'].min()}–{df['month'].max()}]")
        else:
            report.fail(f"{len(bad_months)} rows with month outside 1–12")
            issues += 1

    # arrivals and overnight_stays must be numeric
    for col in ["arrivals", "overnight_stays"]:
        if pd.api.types.is_numeric_dtype(df[col]):
            report.ok(f"'{col}' is numeric — min={df[col].min():,}, max={df[col].max():,}")
        else:
            report.fail(f"'{col}' is not numeric (dtype={df[col].dtype})")
            # attempt coercion
            df[col] = pd.to_numeric(df[col], errors="coerce")
            n_null = df[col].isna().sum()
            report.info(f"Coerced to numeric — {n_null} values became NaN (set to 0)")
            df[col] = df[col].fillna(0).astype(int)
            issues += 1

    return df


# ---------------------------------------------------------------------------
# Dataset overview
# ---------------------------------------------------------------------------
def dataset_overview(df: pd.DataFrame, report: Report) -> None:
    report.section("DATASET OVERVIEW")
    report.info(f"Rows:              {len(df):,}")
    report.info(f"Bundesländer:      {df['bundesland_code'].nunique()}")
    report.info(f"Years:             {df['year'].min()} – {df['year'].max()}")
    report.info(f"Total arrivals:    {df['arrivals'].sum():>15,.0f}")
    report.info(f"Total overnights:  {df['overnight_stays'].sum():>15,.0f}")
    report.info(f"Missing values:    {df.isnull().sum().sum()}")
    report.info("")
    report.info("Rows per Bundesland:")
    for bl, grp in df.groupby("bundesland_code"):
        name = grp["bundesland"].iloc[0]
        report.info(f"  {bl}  {name:<35}  {len(grp):4d} rows")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    report = Report()
    print(f"Reading {FACTS_IN} ...")

    df = pd.read_csv(FACTS_IN)
    report.info(f"Loaded {len(df):,} rows from {FACTS_IN.name}")

    dataset_overview(df, report)

    df = check_duplicates(df, report)
    df = check_negatives(df, report)
    check_completeness(df, report)
    df = check_types(df, report)

    # Final clean output
    df = df.sort_values(["bundesland_code", "year", "month"]).reset_index(drop=True)
    df.to_csv(FACTS_OUT, index=False)
    report.info(f"\nClean dataset saved → {FACTS_OUT.name}  ({len(df):,} rows)")

    report.save(REPORT)

    if report.errors:
        print(f"\n{len(report.errors)} error(s) found — review {REPORT}")
        sys.exit(1)
    else:
        print(f"\nAll checks passed. Clean data ready for KG load.")


if __name__ == "__main__":
    main()
