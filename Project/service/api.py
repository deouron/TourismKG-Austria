"""
TourismKG Austria — FastAPI Service
====================================
Exposes the Knowledge Graph through 4 REST endpoints backed by a live
Apache Jena Fuseki SPARQL endpoint.

Run:
    uvicorn service.api:app --reload --port 8000
    # then open http://localhost:8000/docs

Requires Fuseki to be running:
    cd Project && bash fuseki/start_fuseki.sh
"""

from __future__ import annotations

import json
from typing import Any

import requests
from fastapi import FastAPI, HTTPException, Path, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# ── Configuration ────────────────────────────────────────────────────────────

FUSEKI_URL   = "http://localhost:3030/tourism/sparql"
ONTOLOGY_NS  = "http://tourismkg.at/ontology#"
DATA_NS      = "http://tourismkg.at/data#"

PREFIXES = """
PREFIX tkg:  <http://tourismkg.at/ontology#>
PREFIX data: <http://tourismkg.at/data#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX xsd:  <http://www.w3.org/2001/XMLSchema#>
"""

# ── FastAPI app ───────────────────────────────────────────────────────────────

app = FastAPI(
    title="TourismKG Austria API",
    description=(
        "REST interface for the Austrian Tourism Knowledge Graph.\n\n"
        "Backed by Apache Jena Fuseki · 9 791 base triples · 9 Bundesländer · 2010–2024"
    ),
    version="1.0.0",
    contact={"name": "Dmitry Sidorov", "email": "e12512434@student.tuwien.ac.at"},
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

# ── Helpers ───────────────────────────────────────────────────────────────────

def _sparql_query(query: str) -> list[dict[str, Any]]:
    """Execute a SELECT query against Fuseki and return a list of bindings."""
    try:
        resp = requests.post(
            FUSEKI_URL,
            data={"query": PREFIXES + query},
            headers={"Accept": "application/sparql-results+json"},
            timeout=10,
        )
        resp.raise_for_status()
    except requests.exceptions.ConnectionError:
        raise HTTPException(
            status_code=503,
            detail="Fuseki is not running. Start it with: bash fuseki/start_fuseki.sh",
        )
    except requests.exceptions.HTTPError as exc:
        raise HTTPException(status_code=500, detail=f"Fuseki error: {exc}")

    data = resp.json()
    rows = []
    for binding in data["results"]["bindings"]:
        rows.append({k: v["value"] for k, v in binding.items()})
    return rows


def _region_iri(region_id: str) -> str:
    """
    Accept either a short id (e.g. 'w967' or 'W96-7') or a full IRI.
    Returns a full IRI string ready for SPARQL injection.
    """
    if region_id.startswith("http"):
        return f"<{region_id}>"
    # normalise 'W96-7' → 'w967'
    normalised = region_id.lower().replace("-", "")
    return f"<{DATA_NS}region_{normalised}>"


def _region_label_from_iri(iri: str) -> str:
    """Return just the local name (e.g. region_w967) for display."""
    return iri.rsplit("/", 1)[-1] if "/" in iri else iri


# ── Response models ───────────────────────────────────────────────────────────

class RegionRank(BaseModel):
    region: str
    label: str
    total_stays: int
    total_arrivals: int


class TrendPoint(BaseModel):
    year: int
    overnight_stays: int
    arrivals: int


class ExplainResponse(BaseModel):
    region: str
    label: str
    derived_properties: dict[str, str]
    trend_summary: list[dict[str, Any]]


class SimilarRegion(BaseModel):
    region: str
    label: str
    note: str


# ── Endpoint 1: Top-K regions ─────────────────────────────────────────────────

@app.get(
    "/regions/top",
    response_model=list[RegionRank],
    summary="Top-K regions by overnight stays",
    tags=["Rankings"],
)
def get_top_regions(
    year: int = Query(..., description="Year (2010–2024)", example=2023),
    month: int = Query(0, description="Month 1–12, or 0 for full-year aggregate", ge=0, le=12),
    k: int = Query(5, description="Number of results", ge=1, le=9),
):
    """
    Returns the top-K Austrian Bundesländer ranked by total overnight stays
    for the given year (and optionally month).
    """
    if month == 0:
        query = f"""
        SELECT ?region ?label (SUM(?stays) AS ?total_stays) (SUM(?arr) AS ?total_arrivals)
        WHERE {{
          ?obs a tkg:Observation ;
               tkg:forRegion ?region ;
               tkg:inYear    ?year ;
               tkg:hasOvernightStays ?stays ;
               tkg:hasArrivals       ?arr .
          ?region rdfs:label ?label .
          FILTER(?year = {year})
        }}
        GROUP BY ?region ?label
        ORDER BY DESC(?total_stays)
        LIMIT {k}
        """
    else:
        query = f"""
        SELECT ?region ?label (SUM(?stays) AS ?total_stays) (SUM(?arr) AS ?total_arrivals)
        WHERE {{
          ?obs a tkg:Observation ;
               tkg:forRegion ?region ;
               tkg:inYear    ?year ;
               tkg:inMonth   ?month ;
               tkg:hasOvernightStays ?stays ;
               tkg:hasArrivals       ?arr .
          ?region rdfs:label ?label .
          FILTER(?year  = {year})
          FILTER(?month = {month})
        }}
        GROUP BY ?region ?label
        ORDER BY DESC(?total_stays)
        LIMIT {k}
        """

    rows = _sparql_query(query)
    return [
        RegionRank(
            region=_region_label_from_iri(r["region"]),
            label=r["label"],
            total_stays=int(float(r["total_stays"])),
            total_arrivals=int(float(r["total_arrivals"])),
        )
        for r in rows
    ]


# ── Endpoint 2: Explain a region ──────────────────────────────────────────────

@app.get(
    "/regions/{region_id}/explain",
    response_model=ExplainResponse,
    summary="Full explanation for a region's derived properties",
    tags=["Explainability"],
)
def explain_region(
    region_id: str = Path(
        ...,
        description="Region ID, e.g. w967 (Tyrol) or W96-7",
        example="w967",
    ),
):
    """
    Returns all derived KG properties for a region (e.g. isSeasonalRegion, hasPeakSeason,
    isGrowthHotspot, hasCapacityPressure) plus a year-by-year trend summary that shows
    *why* the rules fired.

    This implements Q2 + Q6 from the SPARQL query catalog.
    """
    iri = _region_iri(region_id)

    # Q6 — all derived tkg: properties
    props_query = f"""
    SELECT ?property ?value
    WHERE {{
      {iri} ?property ?value .
      FILTER(STRSTARTS(STR(?property), "{ONTOLOGY_NS}"))
    }}
    ORDER BY ?property
    """
    props_rows = _sparql_query(props_query)
    derived = {}
    label = region_id
    for r in props_rows:
        short_prop = r["property"].replace(ONTOLOGY_NS, "")
        derived[short_prop] = r["value"]

    # fetch label separately if not in derived props
    label_query = f"""
    SELECT ?label WHERE {{ {iri} rdfs:label ?label . }}
    """
    lbl_rows = _sparql_query(label_query)
    if lbl_rows:
        label = lbl_rows[0]["label"]

    # Q3 — annual trend
    trend_query = f"""
    SELECT ?year (SUM(?stays) AS ?overnight_stays) (SUM(?arr) AS ?arrivals)
    WHERE {{
      ?obs tkg:forRegion {iri} ;
           tkg:inYear    ?year ;
           tkg:hasOvernightStays ?stays ;
           tkg:hasArrivals       ?arr .
    }}
    GROUP BY ?year
    ORDER BY ?year
    """
    trend_rows = _sparql_query(trend_query)
    trend = [
        {"year": int(r["year"]), "overnight_stays": int(float(r["overnight_stays"])), "arrivals": int(float(r["arrivals"]))}
        for r in trend_rows
    ]

    return ExplainResponse(
        region=_region_label_from_iri(iri.strip("<>")),
        label=label,
        derived_properties=derived,
        trend_summary=trend,
    )


# ── Endpoint 3: Annual trend ──────────────────────────────────────────────────

@app.get(
    "/regions/{region_id}/trend",
    response_model=list[TrendPoint],
    summary="Annual time series for a region",
    tags=["Analytics"],
)
def region_trend(
    region_id: str = Path(..., description="Region ID, e.g. w967", example="w967"),
):
    """
    Returns yearly totals (overnight stays + arrivals) for 2010–2024.
    Implements Q3 from the SPARQL query catalog.
    """
    iri = _region_iri(region_id)
    query = f"""
    SELECT ?year (SUM(?stays) AS ?overnight_stays) (SUM(?arr) AS ?arrivals)
    WHERE {{
      ?obs tkg:forRegion {iri} ;
           tkg:inYear    ?year ;
           tkg:hasOvernightStays ?stays ;
           tkg:hasArrivals       ?arr .
    }}
    GROUP BY ?year
    ORDER BY ?year
    """
    rows = _sparql_query(query)
    if not rows:
        raise HTTPException(status_code=404, detail=f"Region '{region_id}' not found in KG.")
    return [
        TrendPoint(
            year=int(r["year"]),
            overnight_stays=int(float(r["overnight_stays"])),
            arrivals=int(float(r["arrivals"])),
        )
        for r in rows
    ]


# ── Endpoint 4: Similar regions (stub — full impl in Step 4/Embeddings) ───────

@app.get(
    "/regions/{region_id}/similar",
    response_model=list[SimilarRegion],
    summary="Regions similar to a given region",
    tags=["Similarity"],
)
def similar_regions(
    region_id: str = Path(..., description="Region ID, e.g. w967", example="w967"),
):
    """
    Returns regions linked by `tkg:isSimilarTo` in the KG.

    If KG embeddings (Step 4 / PyKEEN) have been trained, this returns real
    TransE/RotatE neighbours.  Until then it falls back to a rule-based
    similarity: regions that share the same `hasPeakSeason` value.
    """
    iri = _region_iri(region_id)

    # Try real embedding links first
    embed_query = f"""
    SELECT ?similar ?label
    WHERE {{
      {iri} tkg:isSimilarTo ?similar .
      ?similar rdfs:label ?label .
    }}
    """
    embed_rows = _sparql_query(embed_query)
    if embed_rows:
        return [
            SimilarRegion(
                region=_region_label_from_iri(r["similar"]),
                label=r["label"],
                note="KG embedding similarity (TransE/RotatE)",
            )
            for r in embed_rows
        ]

    # Fallback: find regions with same peak season
    peak_query = f"""
    SELECT ?peakSeason WHERE {{ {iri} tkg:hasPeakSeason ?peakSeason . }}
    """
    peak_rows = _sparql_query(peak_query)
    if not peak_rows:
        raise HTTPException(
            status_code=404,
            detail=f"No similarity data for '{region_id}'. Run embeddings (Step 4) or rules first.",
        )
    peak = peak_rows[0]["peakSeason"]

    fallback_query = f"""
    SELECT ?region ?label
    WHERE {{
      ?region tkg:hasPeakSeason ?ps ;
              rdfs:label ?label .
      FILTER(STR(?ps) = "{peak}")
      FILTER(?region != {iri})
    }}
    """
    rows = _sparql_query(fallback_query)
    return [
        SimilarRegion(
            region=_region_label_from_iri(r["region"]),
            label=r["label"],
            note=f"Rule-based similarity: same peak season ({peak}). "
                 "Run Step 4 (embeddings) for full vector similarity.",
        )
        for r in rows
    ]


# ── Bonus: list all regions ───────────────────────────────────────────────────

@app.get(
    "/regions",
    summary="List all regions with derived properties",
    tags=["Rankings"],
)
def list_regions():
    """
    Lists all 9 Bundesländer with their KG-derived properties.
    Useful as a discovery endpoint before drilling into individual regions.
    """
    query = """
    SELECT DISTINCT ?region ?label ?peak ?seasonal ?hotspot ?capacity
    WHERE {
      ?region a tkg:Region ; rdfs:label ?label .
      OPTIONAL { ?region tkg:hasPeakSeason     ?peak     . }
      OPTIONAL { ?region tkg:isSeasonalRegion  ?seasonal . }
      OPTIONAL { ?region tkg:isGrowthHotspot   ?hotspot  . }
      OPTIONAL { ?region tkg:hasCapacityPressure ?capacity . }
    }
    ORDER BY ?label
    """
    rows = _sparql_query(query)
    result = []
    for r in rows:
        result.append({
            "region": _region_label_from_iri(r["region"]),
            "label":  r["label"],
            "peak_season":       r.get("peak", "—"),
            "is_seasonal":       r.get("seasonal", "—"),
            "is_growth_hotspot": r.get("hotspot",  "—"),
            "capacity_pressure": r.get("capacity", "—"),
        })
    return result
