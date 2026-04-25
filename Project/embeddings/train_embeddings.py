"""
Embeddings — TourismKG Austria  (LO1, LO12)
=============================================
Extracts symbolic triples from the KG (base + rule-derived), enriches them
with discretised numerical features, and trains a TransE knowledge graph
embedding model via PyKEEN.

Outputs (written to embeddings/):
  entity_embeddings.npy   — numpy array (9 regions × embedding_dim)
  entity_to_id.json       — {region_iri_short: row_index}
  id_to_entity.json       — {row_index: region_iri_short}
  training_triples.tsv    — all triples used for training

Usage:
  cd Project
  source .venv/bin/activate
  python embeddings/train_embeddings.py
  # Fuseki is NOT required — falls back to CSV + JSON sources
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

# ── Paths ─────────────────────────────────────────────────────────────────────

ROOT       = Path(__file__).resolve().parent.parent
DATA_DIR   = ROOT / "data" / "processed"
DOCS_DIR   = ROOT / "docs"
OUT_DIR    = ROOT / "embeddings"
OUT_DIR.mkdir(exist_ok=True)

FACTS_CSV  = DATA_DIR / "kg_facts_clean.csv"
TRACES_JSON = DOCS_DIR / "explanation_traces.json"

# ── Region metadata ────────────────────────────────────────────────────────────

REGION_META = {
    "W96-1": {"label": "Burgenland",      "nuts": "AT11", "alpine": False, "capital": False},
    "W96-2": {"label": "Carinthia",       "nuts": "AT21", "alpine": True,  "capital": False},
    "W96-3": {"label": "Lower Austria",   "nuts": "AT12", "alpine": False, "capital": False},
    "W96-4": {"label": "Upper Austria",   "nuts": "AT31", "alpine": False, "capital": False},
    "W96-5": {"label": "Salzburg",        "nuts": "AT32", "alpine": True,  "capital": False},
    "W96-6": {"label": "Styria",          "nuts": "AT22", "alpine": True,  "capital": False},
    "W96-7": {"label": "Tyrol",           "nuts": "AT33", "alpine": True,  "capital": False},
    "W96-8": {"label": "Vorarlberg",      "nuts": "AT34", "alpine": True,  "capital": False},
    "W96-9": {"label": "Vienna",          "nuts": "AT13", "alpine": False, "capital": True},
}

def _iri(code: str) -> str:
    return "region_" + code.lower().replace("-", "")


# ── Step 1: Load base facts ────────────────────────────────────────────────────

def load_base_triples(df: pd.DataFrame) -> list[tuple[str, str, str]]:
    """
    Build triples from the annual aggregate statistics, discretised into
    semantic bands so they can be used as KG relation objects.
    """
    annual = (
        df.groupby("bundesland_code")[["arrivals", "overnight_stays"]]
        .sum()
        .reset_index()
    )

    # Traffic band: low / medium / high  (based on total overnight stays)
    annual["traffic_band"] = pd.qcut(
        annual["overnight_stays"], q=3, labels=["low", "medium", "high"]
    )

    # Average length of stay band
    annual["avg_los"] = annual["overnight_stays"] / annual["arrivals"]
    annual["los_band"] = pd.cut(
        annual["avg_los"],
        bins=[0, 2.2, 3.0, 99],
        labels=["short", "medium", "long"],
    )

    # Growth band: compare 2022-2024 avg vs 2010-2014 avg
    early = df[df["year"].isin([2010, 2011, 2012, 2013, 2014])]
    late  = df[df["year"].isin([2022, 2023, 2024])]
    early_avg = early.groupby("bundesland_code")["overnight_stays"].mean()
    late_avg  = late.groupby("bundesland_code")["overnight_stays"].mean()
    growth    = (late_avg / early_avg - 1).rename("growth_rate")
    annual    = annual.join(growth, on="bundesland_code")
    annual["growth_band"] = pd.cut(
        annual["growth_rate"],
        bins=[-99, 0.05, 0.20, 99],
        labels=["stable", "growing", "fast_growing"],
    )

    triples: list[tuple[str, str, str]] = []
    for _, row in annual.iterrows():
        code = row["bundesland_code"]
        iri  = _iri(code)
        meta = REGION_META.get(code, {})

        triples.append((iri, "hasTrafficBand",    str(row["traffic_band"])))
        triples.append((iri, "hasLengthOfStay",   str(row["los_band"])))
        triples.append((iri, "hasGrowthBand",     str(row["growth_band"])))
        triples.append((iri, "isAlpine",          str(meta.get("alpine",  False)).lower()))
        triples.append((iri, "isCapitalCity",     str(meta.get("capital", False)).lower()))

    print(f"  Base triples (discretised stats + geography): {len(triples)}")
    return triples


# ── Step 2: Load derived triples from explanation traces ───────────────────────

def load_derived_triples(traces_path: Path) -> list[tuple[str, str, str]]:
    """
    Reads docs/explanation_traces.json and converts each derived fact to a
    symbolic triple:  (region_iri, property_short, value)
    """
    with open(traces_path) as f:
        traces = json.load(f)

    property_map = {
        "tkg:isSeasonalRegion":   "isSeasonalRegion",
        "tkg:hasPeakSeason":      "hasPeakSeason",
        "tkg:isGrowthHotspot":    "isGrowthHotspot",
        "tkg:hasCapacityPressure":"hasCapacityPressure",
    }

    seen: set[tuple[str, str, str]] = set()
    triples: list[tuple[str, str, str]] = []
    for t in traces:
        iri   = _iri(t["region_code"])
        prop  = property_map.get(t["property"], t["property"].replace("tkg:", ""))
        value = t["value"]
        triple = (iri, prop, value)
        if triple not in seen:
            seen.add(triple)
            triples.append(triple)

    print(f"  Derived triples (from rules / explanation_traces.json): {len(triples)}")
    return triples


# ── Step 3: Add seasonal month triples ────────────────────────────────────────

def load_seasonal_triples(df: pd.DataFrame) -> list[tuple[str, str, str]]:
    """
    For each region, discretise peak-month share into 'low'/'high' seasonality
    intensity and add a 'hasPeakMonth' triple.
    """
    monthly = df.groupby(["bundesland_code", "month"])["overnight_stays"].sum().reset_index()
    annual  = df.groupby("bundesland_code")["overnight_stays"].sum().rename("annual")
    monthly = monthly.join(annual, on="bundesland_code")
    monthly["share"] = monthly["overnight_stays"] / monthly["annual"]

    peak_month = monthly.loc[monthly.groupby("bundesland_code")["share"].idxmax()]

    MONTH_NAMES = {
        1:"Jan",2:"Feb",3:"Mar",4:"Apr",5:"May",6:"Jun",
        7:"Jul",8:"Aug",9:"Sep",10:"Oct",11:"Nov",12:"Dec",
    }
    triples = []
    for _, row in peak_month.iterrows():
        iri = _iri(row["bundesland_code"])
        triples.append((iri, "hasPeakMonth", MONTH_NAMES[int(row["month"])]))
        intensity = "high" if row["share"] > 0.18 else "medium" if row["share"] > 0.14 else "low"
        triples.append((iri, "hasSeasonalIntensity", intensity))

    print(f"  Seasonal triples (peak month + intensity): {len(triples)}")
    return triples


# ── Step 4: Train TransE ──────────────────────────────────────────────────────

def _train_pykeen(
    triples: list[tuple[str, str, str]],
) -> tuple[np.ndarray, dict, dict]:
    """Train TransE via PyKEEN (preferred)."""
    import torch
    from pykeen.triples import TriplesFactory
    from pykeen.models import TransE
    from pykeen.training import SLCWATrainingLoop
    from pykeen.losses import MarginRankingLoss

    arr = np.array(triples, dtype=str)
    tf  = TriplesFactory.from_labeled_triples(arr, create_inverse_triples=False)

    print(f"  Entities : {tf.num_entities}")
    print(f"  Relations: {tf.num_relations}")
    print("  Backend  : PyKEEN (TransE + SLCWATrainingLoop)")

    model = TransE(
        triples_factory=tf,
        embedding_dim=16,
        scoring_fct_norm=1,
        random_seed=42,
    )

    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    loop = SLCWATrainingLoop(
        model=model,
        triples_factory=tf,
        optimizer=optimizer,
    )

    loop.train(
        triples_factory=tf,
        num_epochs=500,
        batch_size=min(32, len(triples)),
        use_tqdm=True,
    )

    entity_embs = (
        model.entity_representations[0](indices=None).detach().cpu().numpy()
    )
    entity_to_id: dict[str, int] = tf.entity_to_id
    id_to_entity: dict[int, str] = {v: k for k, v in entity_to_id.items()}
    return entity_embs, entity_to_id, id_to_entity


def _train_numpy(
    triples: list[tuple[str, str, str]],
    embedding_dim: int = 16,
    num_epochs: int = 800,
    lr: float = 0.02,
    margin: float = 1.0,
) -> tuple[np.ndarray, dict, dict]:
    """
    Lightweight TransE implementation in pure NumPy — runs without PyKEEN / torch.
    Optimises margin-based ranking loss with SGD.
    """
    rng = np.random.default_rng(42)

    # Index entities and relations
    entities  = sorted({t for triple in triples for t in (triple[0], triple[2])})
    relations = sorted({triple[1] for triple in triples})
    e2id = {e: i for i, e in enumerate(entities)}
    r2id = {r: i for i, r in enumerate(relations)}

    n_e, n_r = len(e2id), len(r2id)
    print(f"  Entities : {n_e}")
    print(f"  Relations: {n_r}")
    print("  Backend  : NumPy TransE (PyKEEN not available)")

    # Initialise embeddings
    E = rng.normal(0, 0.1, (n_e, embedding_dim)).astype(np.float32)
    R = rng.normal(0, 0.1, (n_r, embedding_dim)).astype(np.float32)
    E /= np.linalg.norm(E, axis=1, keepdims=True) + 1e-8

    triples_idx = np.array(
        [(e2id[h], r2id[r], e2id[t]) for h, r, t in triples], dtype=np.int32
    )

    def _score(h_idx, r_idx, t_idx):
        return np.linalg.norm(E[h_idx] + R[r_idx] - E[t_idx], axis=-1)

    for epoch in range(num_epochs):
        np.random.shuffle(triples_idx)
        total_loss = 0.0
        for h, r, t in triples_idx:
            # Corrupt tail
            t_neg = rng.integers(n_e)
            while t_neg == t:
                t_neg = rng.integers(n_e)

            s_pos = _score(h, r, t)
            s_neg = _score(h, r, t_neg)
            loss  = max(0.0, margin + s_pos - s_neg)
            total_loss += loss

            if loss > 0:
                grad = (E[h] + R[r] - E[t]) / (s_pos + 1e-8)
                E[h] -= lr * grad
                R[r] -= lr * grad
                E[t] += lr * grad
                grad_neg = (E[h] + R[r] - E[t_neg]) / (s_neg + 1e-8)
                E[h] += lr * grad_neg
                R[r] += lr * grad_neg
                E[t_neg] -= lr * grad_neg
                # Re-normalise entity embeddings
                for idx in (h, t, t_neg):
                    norm = np.linalg.norm(E[idx])
                    if norm > 1.0:
                        E[idx] /= norm

        if (epoch + 1) % 100 == 0:
            print(f"  Epoch {epoch+1:4d}/{num_epochs}  loss={total_loss:.2f}")

    id_to_entity = {v: k for k, v in e2id.items()}
    return E, e2id, id_to_entity


def train_model(triples: list[tuple[str, str, str]]) -> tuple[np.ndarray, dict, dict]:
    """
    Train a TransE model. Uses PyKEEN if available, falls back to NumPy implementation.
    Returns (embedding_matrix, entity_to_id, id_to_entity).
    """
    print(f"\nTraining TransE on {len(triples)} triples …")
    try:
        import pykeen  # noqa: F401
        return _train_pykeen(triples)
    except ImportError:
        print("  (PyKEEN not found — using built-in NumPy TransE)")
        return _train_numpy(triples)


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("TourismKG Austria — Embedding training (LO1 / LO12)")
    print("=" * 60)

    # Load source data
    df = pd.read_csv(FACTS_CSV)
    print(f"\nLoaded kg_facts_clean.csv — {len(df)} rows\n")

    # Build triple corpus
    print("Building triple corpus:")
    triples: list[tuple[str, str, str]] = []
    triples.extend(load_base_triples(df))
    triples.extend(load_derived_triples(TRACES_JSON))
    triples.extend(load_seasonal_triples(df))

    # Remove duplicate triples
    triples = list(dict.fromkeys(triples))
    print(f"\nTotal unique triples: {len(triples)}")

    # Save training triples
    tsv_path = OUT_DIR / "training_triples.tsv"
    pd.DataFrame(triples, columns=["subject", "predicate", "object"]).to_csv(
        tsv_path, sep="\t", index=False
    )
    print(f"Saved training triples → {tsv_path.relative_to(ROOT)}")

    # Train
    entity_embs, entity_to_id, id_to_entity = train_model(triples)

    # Filter: keep only the 9 region entities (exclude value nodes)
    region_iris = {_iri(c) for c in REGION_META}
    region_e2id = {e: idx for e, idx in entity_to_id.items() if e in region_iris}

    region_matrix = np.stack([entity_embs[idx] for e, idx in sorted(region_e2id.items())])
    sorted_labels  = [e for e, _ in sorted(region_e2id.items())]

    # Build human-readable label map
    code_by_iri = {_iri(c): c for c in REGION_META}
    label_by_iri = {_iri(c): v["label"] for c, v in REGION_META.items()}

    # Save outputs
    emb_path  = OUT_DIR / "entity_embeddings.npy"
    e2id_path = OUT_DIR / "entity_to_id.json"
    i2e_path  = OUT_DIR / "id_to_entity.json"
    labels_path = OUT_DIR / "region_labels.json"

    np.save(emb_path, entity_embs)
    with open(e2id_path, "w") as f:
        json.dump(entity_to_id, f, indent=2)
    with open(i2e_path, "w") as f:
        json.dump({str(k): v for k, v in id_to_entity.items()}, f, indent=2)
    with open(labels_path, "w") as f:
        json.dump(label_by_iri, f, indent=2)

    print(f"\nSaved embeddings     → {emb_path.relative_to(ROOT)}")
    print(f"Saved entity_to_id   → {e2id_path.relative_to(ROOT)}")
    print(f"Saved region_labels  → {labels_path.relative_to(ROOT)}")

    # Quick preview — pairwise cosine similarity of regions
    from sklearn.metrics.pairwise import cosine_similarity

    region_indices = [entity_to_id[e] for e in sorted_labels]
    region_vecs    = entity_embs[region_indices]
    sim_matrix     = cosine_similarity(region_vecs)

    print("\nPairwise cosine similarity (region entities):\n")
    labels_short = [label_by_iri[e][:8] for e in sorted_labels]
    header = f"{'':12s}" + "".join(f"{l:10s}" for l in labels_short)
    print(header)
    for i, row_lbl in enumerate(labels_short):
        row = f"{row_lbl:12s}" + "".join(f"{sim_matrix[i,j]:10.3f}" for j in range(len(labels_short)))
        print(row)

    print("\nDone. Run embeddings/similar_regions.py to materialise into KG.")


if __name__ == "__main__":
    main()
