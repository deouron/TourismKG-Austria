"""
Unit tests for TourismKG Austria — Rule Engine
===============================================
Uses synthetic DataFrames with known values so every assertion
is fully deterministic — no Fuseki or external data needed.

Run: pytest tests/test_rules.py -v
"""

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rules.rule_engine import (
    rule_seasonal_region,
    rule_winter_peak,
    rule_summer_peak,
    rule_growth_hotspot,
    rule_capacity_pressure,
    run_all_rules,
    THRESHOLD_SEASONAL_SHARE,
    THRESHOLD_GROWTH_YOY,
)


# ── Helpers ──────────────────────────────────────────────────────────────────

def make_df(rows: list[dict]) -> pd.DataFrame:
    """Build a minimal fact DataFrame from a list of dicts."""
    df = pd.DataFrame(rows)
    for col in ("year", "month", "overnight_stays", "arrivals"):
        if col not in df.columns:
            df[col] = 0
    return df


def uniform_region(code: str, label: str,
                   years: list[int], monthly: dict[int, int]) -> list[dict]:
    """Return rows for one region with the same monthly pattern each year."""
    rows = []
    for yr in years:
        for mo, nights in monthly.items():
            rows.append({
                "bundesland_code": code,
                "bundesland": label,
                "year": yr,
                "month": mo,
                "overnight_stays": nights,
                "arrivals": nights // 4,
            })
    return rows


def _codes(results) -> set[str]:
    return {r.region_code for r in results}


def _values(results, rule: str) -> dict[str, str]:
    return {r.region_code: r.value for r in results if r.rule_name == rule}


# ── TEST 1: SeasonalRegion fires when peak-month share is high ────────────────

def test_seasonal_region_fires():
    # Region A: July = 40% of annual → clearly seasonal
    monthly = {m: 100 for m in range(1, 13)}
    monthly[7] = 700           # July = 700 / (700 + 11*100) = 38.9%
    rows = uniform_region("W96-T", "TestRegion", [2020, 2021, 2022], monthly)
    df = make_df(rows)
    results = rule_seasonal_region(df)
    assert "W96-T" in _codes(results), "SeasonalRegion should fire for high peak-month share"


# ── TEST 2: SeasonalRegion does NOT fire when months are even ─────────────────

def test_seasonal_region_no_fire_flat():
    # Perfectly flat — every month = 100 → share = 1/12 ≈ 8.3%
    monthly = {m: 100 for m in range(1, 13)}
    rows = uniform_region("W96-F", "FlatRegion", [2020, 2021], monthly)
    df = make_df(rows)
    results = rule_seasonal_region(df)
    assert "W96-F" not in _codes(results), "SeasonalRegion should NOT fire for flat distribution"


# ── TEST 3: WinterPeak fires when winter > summer ────────────────────────────

def test_winter_peak_fires():
    # Dec/Jan/Feb = 1000 each; Jun/Jul/Aug = 200 each → winter dominant
    monthly = {m: 200 for m in range(1, 13)}
    for m in (12, 1, 2):
        monthly[m] = 1000
    rows = uniform_region("W96-W", "WinterReg", [2020, 2021], monthly)
    df = make_df(rows)
    results = rule_winter_peak(df)
    assert "W96-W" in _codes(results)
    assert _values(results, "WinterPeak")["W96-W"] == "winter"


# ── TEST 4: WinterPeak does NOT fire for summer-dominant region ───────────────

def test_winter_peak_no_fire_for_summer():
    # Jun/Jul/Aug = 1000; Dec/Jan/Feb = 100
    monthly = {m: 300 for m in range(1, 13)}
    for m in (6, 7, 8):
        monthly[m] = 1000
    rows = uniform_region("W96-S", "SummerReg", [2020, 2021], monthly)
    df = make_df(rows)
    results = rule_winter_peak(df)
    assert "W96-S" not in _codes(results), "WinterPeak should NOT fire for summer region"


# ── TEST 5: SummerPeak fires when summer > winter ────────────────────────────

def test_summer_peak_fires():
    monthly = {m: 200 for m in range(1, 13)}
    for m in (6, 7, 8):
        monthly[m] = 1500
    rows = uniform_region("W96-S2", "SummerReg2", [2021, 2022], monthly)
    df = make_df(rows)
    results = rule_summer_peak(df)
    assert "W96-S2" in _codes(results)
    assert _values(results, "SummerPeak")["W96-S2"] == "summer"


# ── TEST 6: GrowthHotspot fires for 2 consecutive years > 10% ────────────────

def test_growth_hotspot_fires():
    # Year-over-year: 1000 → 1200 (+20%) → 1400 (+17%) → consecutive!
    rows = []
    for yr, total in [(2020, 1_200_000), (2021, 1_440_000), (2022, 1_700_000)]:
        for mo in range(1, 13):
            rows.append({
                "bundesland_code": "W96-G",
                "bundesland": "GrowthReg",
                "year": yr, "month": mo,
                "overnight_stays": total // 12,
                "arrivals": total // 48,
            })
    df = make_df(rows)
    results = rule_growth_hotspot(df)
    assert "W96-G" in _codes(results), "GrowthHotspot should fire for 2 consecutive YoY > 10%"
    ev = [r.evidence for r in results if r.region_code == "W96-G"][0]
    assert ev["consecutive_growth_years"] >= 2


# ── TEST 7: GrowthHotspot does NOT fire for single year growth ────────────────

def test_growth_hotspot_no_fire_single_year():
    # Only 2021→2022 is > 10%; other years flat
    base = 1_000_000
    rows = []
    for yr, total in [(2020, base), (2021, base), (2022, int(base * 1.5)), (2023, int(base * 1.5))]:
        for mo in range(1, 13):
            rows.append({
                "bundesland_code": "W96-N",
                "bundesland": "NoConsecReg",
                "year": yr, "month": mo,
                "overnight_stays": total // 12,
                "arrivals": total // 48,
            })
    df = make_df(rows)
    results = rule_growth_hotspot(df)
    assert "W96-N" not in _codes(results), \
        "GrowthHotspot should NOT fire if no 2 consecutive years with > 10%"


# ── TEST 8: CapacityPressure fires when nights/bed > threshold ────────────────

def test_capacity_pressure_fires():
    # 10,000 beds, peak month = 200,000 nights → 20 nights/bed > 15
    monthly = {m: 50_000 for m in range(1, 13)}
    monthly[8] = 200_000
    rows = uniform_region("W96-C", "CapReg", [2020, 2021, 2022], monthly)
    df = make_df(rows)
    results = rule_capacity_pressure(df, bed_capacity={"W96-C": 10_000})
    assert "W96-C" in _codes(results)
    assert _values(results, "CapacityPressure")["W96-C"] == "high"


# ── TEST 9: CapacityPressure does NOT fire when ratio is low ──────────────────

def test_capacity_pressure_no_fire_large_capacity():
    # 500,000 beds, peak month = 200,000 → 0.4 nights/bed < 15
    monthly = {m: 50_000 for m in range(1, 13)}
    monthly[8] = 200_000
    rows = uniform_region("W96-L", "LargeCapReg", [2020, 2021], monthly)
    df = make_df(rows)
    results = rule_capacity_pressure(df, bed_capacity={"W96-L": 500_000})
    assert "W96-L" not in _codes(results), \
        "CapacityPressure should NOT fire when beds are abundant"


# ── TEST 10: run_all_rules returns correct rule names ────────────────────────

def test_run_all_rules_returns_expected_rule_names():
    # Winter region + high capacity pressure
    monthly = {m: 100 for m in range(1, 13)}
    for m in (12, 1, 2):
        monthly[m] = 800
    monthly[2] = 1200  # peak month with high share
    rows = uniform_region("W96-A", "AllRulesReg", [2020, 2021, 2022], monthly)
    df = make_df(rows)
    results = run_all_rules(df)
    rule_names = {r.rule_name for r in results}
    # WinterPeak should fire
    assert "WinterPeak" in rule_names
    # SeasonalRegion should fire (Feb ~36% of year)
    assert "SeasonalRegion" in rule_names
    # All rule names are from the expected set
    valid = {"SeasonalRegion", "WinterPeak", "SummerPeak",
             "GrowthHotspot", "CapacityPressure"}
    assert rule_names.issubset(valid), f"Unexpected rule names: {rule_names - valid}"


# ── TEST 11 (bonus): Evidence fields are populated ────────────────────────────

def test_evidence_fields_present():
    monthly = {m: 100 for m in range(1, 13)}
    monthly[7] = 800
    rows = uniform_region("W96-E", "EvidenceReg", [2021, 2022, 2023], monthly)
    df = make_df(rows)
    results = rule_seasonal_region(df)
    assert results, "Expected at least one result"
    ev = results[0].evidence
    assert "avg_peak_month_share" in ev
    assert "years_analysed" in ev
    assert ev["years_analysed"] == 3
    assert ev["avg_peak_month_share"] > THRESHOLD_SEASONAL_SHARE
