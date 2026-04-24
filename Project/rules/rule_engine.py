"""
Rule Engine — TourismKG Austria
================================
Pure-Python rule functions that operate on a pandas DataFrame.
Designed to be testable without Fuseki.

Each function returns a list of RuleResult named tuples with:
  - region_code   : e.g. "W96-7"
  - region_label  : e.g. "Tyrol"
  - rule_name     : e.g. "WinterPeak"
  - property      : RDF property name
  - value         : derived value ("true", "winter", …)
  - evidence      : dict with the numbers that triggered the rule
  - threshold     : human-readable threshold description

DataFrame expected columns:
  bundesland_code, bundesland, year, month, arrivals, overnight_stays
"""

from dataclasses import dataclass, field
from typing import Any

import pandas as pd

# ── Thresholds (calibrated against 2010–2024 Austrian data) ─────────────────
THRESHOLD_SEASONAL_SHARE   = 0.16   # peak month > 16% of annual total
THRESHOLD_WINTER_RATIO     = 1.0    # sum(Dec+Jan+Feb) > sum(Jun+Jul+Aug)
THRESHOLD_GROWTH_YOY       = 0.10   # year-over-year growth > 10%
THRESHOLD_GROWTH_CONSEC    = 2      # at least 2 consecutive years
THRESHOLD_CAPACITY_RATIO   = 15.0   # peak-month nights / bed capacity > 15

WINTER_MONTHS = frozenset({12, 1, 2})
SUMMER_MONTHS = frozenset({6, 7, 8})

# Approximate bed capacity (annual avg) from Statistik Austria
# Source: Beherbergungsstatistik — Betriebe und Betten nach Bundesland
BED_CAPACITY: dict[str, int] = {
    "W96-1":  35_000,   # Burgenland
    "W96-2":  95_000,   # Carinthia
    "W96-3":  60_000,   # Lower Austria
    "W96-4":  65_000,   # Upper Austria
    "W96-5": 175_000,   # Salzburg
    "W96-6":  90_000,   # Styria
    "W96-7": 320_000,   # Tyrol
    "W96-8":  65_000,   # Vorarlberg
    "W96-9":  85_000,   # Vienna
}


@dataclass
class RuleResult:
    region_code:  str
    region_label: str
    rule_name:    str
    rdf_property: str
    value:        str
    evidence:     dict[str, Any] = field(default_factory=dict)
    threshold:    str = ""


# ── Helper ───────────────────────────────────────────────────────────────────

def _label(df: pd.DataFrame, code: str) -> str:
    rows = df[df["bundesland_code"] == code]["bundesland"]
    if rows.empty:
        return code
    raw = rows.iloc[0]
    # strip "<AT11>" suffix
    import re
    return re.sub(r"\s*<[^>]+>", "", str(raw)).strip()


# ── Rule 1: SeasonalRegion ───────────────────────────────────────────────────

def rule_seasonal_region(df: pd.DataFrame) -> list[RuleResult]:
    """
    A region is seasonal if its average peak-month share across all years
    exceeds THRESHOLD_SEASONAL_SHARE.

    peak_month_share(year) = max_monthly_nights / annual_nights
    avg_share = mean over all years
    """
    results = []
    annual = (
        df.groupby(["bundesland_code", "year"])["overnight_stays"]
        .agg(annual="sum", peak="max")
        .reset_index()
    )
    annual["share"] = annual["peak"] / annual["annual"]
    avg_share = annual.groupby("bundesland_code")["share"].mean()

    for code, share in avg_share.items():
        if share > THRESHOLD_SEASONAL_SHARE:
            results.append(RuleResult(
                region_code=code,
                region_label=_label(df, code),
                rule_name="SeasonalRegion",
                rdf_property="tkg:isSeasonalRegion",
                value="true",
                evidence={
                    "avg_peak_month_share": round(float(share), 4),
                    "years_analysed": int(annual[annual["bundesland_code"] == code].shape[0]),
                },
                threshold=f"avg peak-month share > {THRESHOLD_SEASONAL_SHARE:.0%}",
            ))
    return results


# ── Rule 2: WinterPeak ───────────────────────────────────────────────────────

def rule_winter_peak(df: pd.DataFrame) -> list[RuleResult]:
    """
    A region has a winter peak if total overnight stays in Dec/Jan/Feb
    exceed total stays in Jun/Jul/Aug (across all years).
    """
    results = []
    winter = df[df["month"].isin(WINTER_MONTHS)].groupby("bundesland_code")["overnight_stays"].sum()
    summer = df[df["month"].isin(SUMMER_MONTHS)].groupby("bundesland_code")["overnight_stays"].sum()

    for code in df["bundesland_code"].unique():
        w = int(winter.get(code, 0))
        s = int(summer.get(code, 0))
        if s > 0 and w / s > THRESHOLD_WINTER_RATIO:
            results.append(RuleResult(
                region_code=code,
                region_label=_label(df, code),
                rule_name="WinterPeak",
                rdf_property="tkg:hasPeakSeason",
                value="winter",
                evidence={
                    "winter_total": w,
                    "summer_total": s,
                    "winter_summer_ratio": round(w / s, 3),
                    "winter_months": "Dec, Jan, Feb",
                    "summer_months": "Jun, Jul, Aug",
                },
                threshold=f"sum(Dec+Jan+Feb) / sum(Jun+Jul+Aug) > {THRESHOLD_WINTER_RATIO}",
            ))
    return results


# ── Rule 3: SummerPeak ───────────────────────────────────────────────────────

def rule_summer_peak(df: pd.DataFrame) -> list[RuleResult]:
    """
    A region has a summer peak if total overnight stays in Jun/Jul/Aug
    exceed total stays in Dec/Jan/Feb (across all years).
    """
    results = []
    winter = df[df["month"].isin(WINTER_MONTHS)].groupby("bundesland_code")["overnight_stays"].sum()
    summer = df[df["month"].isin(SUMMER_MONTHS)].groupby("bundesland_code")["overnight_stays"].sum()

    for code in df["bundesland_code"].unique():
        w = int(winter.get(code, 0))
        s = int(summer.get(code, 0))
        if w > 0 and s / w > THRESHOLD_WINTER_RATIO:
            results.append(RuleResult(
                region_code=code,
                region_label=_label(df, code),
                rule_name="SummerPeak",
                rdf_property="tkg:hasPeakSeason",
                value="summer",
                evidence={
                    "summer_total": s,
                    "winter_total": w,
                    "summer_winter_ratio": round(s / w, 3),
                    "summer_months": "Jun, Jul, Aug",
                    "winter_months": "Dec, Jan, Feb",
                },
                threshold=f"sum(Jun+Jul+Aug) / sum(Dec+Jan+Feb) > {THRESHOLD_WINTER_RATIO}",
            ))
    return results


# ── Rule 4: GrowthHotspot ────────────────────────────────────────────────────

def rule_growth_hotspot(df: pd.DataFrame) -> list[RuleResult]:
    """
    A region is a growth hotspot if it has at least
    THRESHOLD_GROWTH_CONSEC consecutive years with YoY growth > THRESHOLD_GROWTH_YOY.
    """
    results = []
    annual = (
        df.groupby(["bundesland_code", "year"])["overnight_stays"]
        .sum()
        .reset_index()
        .sort_values(["bundesland_code", "year"])
    )
    annual["yoy"] = annual.groupby("bundesland_code")["overnight_stays"].pct_change()

    for code, grp in annual.groupby("bundesland_code"):
        grp = grp.dropna(subset=["yoy"]).sort_values("year")
        hot_years = grp[grp["yoy"] > THRESHOLD_GROWTH_YOY][["year", "yoy"]]

        # find consecutive runs
        max_consec = 0
        best_run: list[tuple[int, float]] = []
        current_run: list[tuple[int, float]] = []

        for _, row in hot_years.iterrows():
            yr = int(row["year"])
            if current_run and yr != current_run[-1][0] + 1:
                current_run = []
            current_run.append((yr, float(row["yoy"])))
            if len(current_run) > max_consec:
                max_consec = len(current_run)
                best_run = list(current_run)

        if max_consec >= THRESHOLD_GROWTH_CONSEC:
            results.append(RuleResult(
                region_code=code,
                region_label=_label(df, code),
                rule_name="GrowthHotspot",
                rdf_property="tkg:isGrowthHotspot",
                value="true",
                evidence={
                    "consecutive_growth_years": max_consec,
                    "best_run": [
                        {"year": y, "yoy_pct": round(r * 100, 1)}
                        for y, r in best_run
                    ],
                    "threshold_pct": THRESHOLD_GROWTH_YOY * 100,
                },
                threshold=(
                    f"YoY growth > {THRESHOLD_GROWTH_YOY:.0%} "
                    f"for >= {THRESHOLD_GROWTH_CONSEC} consecutive years"
                ),
            ))
    return results


# ── Rule 5: CapacityPressure ─────────────────────────────────────────────────

def rule_capacity_pressure(df: pd.DataFrame,
                           bed_capacity: dict[str, int] | None = None) -> list[RuleResult]:
    """
    A region has high capacity pressure if its peak-month overnight stays
    divided by bed capacity exceed THRESHOLD_CAPACITY_RATIO.

    nights_per_bed = peak_month_nights / bed_capacity
    """
    if bed_capacity is None:
        bed_capacity = BED_CAPACITY

    results = []
    # Use average peak month across all years for stability
    monthly = (
        df.groupby(["bundesland_code", "month"])["overnight_stays"]
        .mean()
        .reset_index(name="avg_nights")
    )

    for code, grp in monthly.groupby("bundesland_code"):
        if code not in bed_capacity:
            continue
        beds = bed_capacity[code]
        peak_row = grp.loc[grp["avg_nights"].idxmax()]
        peak_month = int(peak_row["month"])
        peak_nights = float(peak_row["avg_nights"])
        ratio = peak_nights / beds

        if ratio > THRESHOLD_CAPACITY_RATIO:
            month_names = {1:"Jan",2:"Feb",3:"Mar",4:"Apr",5:"May",6:"Jun",
                           7:"Jul",8:"Aug",9:"Sep",10:"Oct",11:"Nov",12:"Dec"}
            results.append(RuleResult(
                region_code=code,
                region_label=_label(df, code),
                rule_name="CapacityPressure",
                rdf_property="tkg:hasCapacityPressure",
                value="high",
                evidence={
                    "peak_month": month_names[peak_month],
                    "avg_peak_nights": int(peak_nights),
                    "bed_capacity": beds,
                    "nights_per_bed": round(ratio, 2),
                },
                threshold=f"avg peak-month nights / bed capacity > {THRESHOLD_CAPACITY_RATIO}",
            ))
    return results


# ── Run all rules ─────────────────────────────────────────────────────────────

def run_all_rules(df: pd.DataFrame) -> list[RuleResult]:
    all_results: list[RuleResult] = []
    all_results += rule_seasonal_region(df)
    all_results += rule_winter_peak(df)
    all_results += rule_summer_peak(df)
    all_results += rule_growth_hotspot(df)
    all_results += rule_capacity_pressure(df)
    return all_results
