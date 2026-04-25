"""
Similar Regions — TourismKG Austria  (LO1, LO12)
=================================================
Loads trained entity embeddings, computes cosine similarity for each of the
9 Austrian Bundesländer, and materialises the results as RDF triples:

    (data:region_w967, tkg:isSimilarTo, data:region_w965)  — Tyrol → Salzburg
    (data:region_w967, tkg:similarityScore, "0.94")

The triples are inserted into Fuseki and immediately queryable via:
    GET /regions/{id}/similar   (service/api.py)

Usage:
    cd Project
    source .venv/bin/activate
    python embeddings/similar_regions.py [--top-k 5] [--no-fuseki]

    --no-fuseki  : skip Fuseki insert, only print results
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

try:
    from sklearn.metrics.pairwise import cosine_similarity
except ImportError:
    raise ImportError("Run: pip install scikit-learn")

# ── Paths ─────────────────────────────────────────────────────────────────────

ROOT     = Path(__file__).resolve().parent.parent
EMB_DIR  = ROOT / "embeddings"

EMB_PATH    = EMB_DIR / "entity_embeddings.npy"
E2ID_PATH   = EMB_DIR / "entity_to_id.json"
LABELS_PATH = EMB_DIR / "region_labels.json"

FUSEKI_URL   = "http://localhost:3030/tourism"
ONTOLOGY_NS  = "http://tourismkg.at/ontology#"
DATA_NS      = "http://tourismkg.at/data#"


# ── Helpers ───────────────────────────────────────────────────────────────────

def _iri_short(code: str) -> str:
    return "region_" + code.lower().replace("-", "")

REGION_CODES = ["W96-1","W96-2","W96-3","W96-4","W96-5","W96-6","W96-7","W96-8","W96-9"]
REGION_IRIS  = [_iri_short(c) for c in REGION_CODES]


# ── Step 1: Load embeddings ───────────────────────────────────────────────────

def load_embeddings() -> tuple[np.ndarray, dict[str, int], dict[str, str]]:
    if not EMB_PATH.exists():
        raise FileNotFoundError(
            f"{EMB_PATH} not found. Run 'python embeddings/train_embeddings.py' first."
        )
    entity_embs  = np.load(EMB_PATH)
    entity_to_id = json.loads(E2ID_PATH.read_text())
    label_map    = json.loads(LABELS_PATH.read_text())
    return entity_embs, entity_to_id, label_map


# ── Step 2: Compute similarity ────────────────────────────────────────────────

def compute_top_k(
    entity_embs: np.ndarray,
    entity_to_id: dict[str, int],
    label_map: dict[str, str],
    top_k: int = 5,
) -> dict[str, list[dict]]:
    """
    For each region entity, return the top-k most similar regions (by cosine
    similarity), excluding the region itself.
    """
    # Filter to the 9 region entities only
    available = [iri for iri in REGION_IRIS if iri in entity_to_id]
    if not available:
        raise ValueError(
            "No region entities found in entity_to_id. "
            "Check that train_embeddings.py ran successfully."
        )

    indices = [entity_to_id[iri] for iri in available]
    vectors = entity_embs[indices]

    sim_matrix = cosine_similarity(vectors)  # shape (n, n)

    results: dict[str, list[dict]] = {}
    for i, src_iri in enumerate(available):
        scores = [(available[j], float(sim_matrix[i, j]))
                  for j in range(len(available)) if j != i]
        scores.sort(key=lambda x: x[1], reverse=True)
        top = scores[:top_k]
        results[src_iri] = [
            {
                "iri":   nbr_iri,
                "label": label_map.get(nbr_iri, nbr_iri),
                "score": round(score, 4),
            }
            for nbr_iri, score in top
        ]

    return results


# ── Step 3: Print results ─────────────────────────────────────────────────────

def print_results(
    results: dict[str, list[dict]],
    label_map: dict[str, str],
) -> None:
    print("\n" + "=" * 65)
    print("Top-K similar regions (cosine similarity on TransE embeddings)")
    print("=" * 65)
    for src_iri, neighbours in results.items():
        src_label = label_map.get(src_iri, src_iri)
        print(f"\n{src_label}")
        for rank, nbr in enumerate(neighbours, 1):
            print(f"  {rank}. {nbr['label']:20s}  score={nbr['score']:.4f}")


# ── Step 4: Materialise into Fuseki ───────────────────────────────────────────

def build_insert_query(results: dict[str, list[dict]]) -> str:
    """
    Build a SPARQL INSERT DATA query for all isSimilarTo triples.
    """
    lines = []
    for src_iri, neighbours in results.items():
        src_full = f"{DATA_NS}{src_iri}"
        for nbr in neighbours:
            nbr_full  = f"{DATA_NS}{nbr['iri']}"
            score_str = str(nbr["score"])
            lines.append(
                f'  <{src_full}> <{ONTOLOGY_NS}isSimilarTo> <{nbr_full}> .'
            )
            lines.append(
                f'  <{src_full}> <{ONTOLOGY_NS}similarityScore_{nbr["iri"]}>'
                f' "{score_str}"^^<http://www.w3.org/2001/XMLSchema#decimal> .'
            )

    body = "\n".join(lines)
    return f"INSERT DATA {{\n{body}\n}}"


def clear_old_similarity_triples() -> bool:
    """Delete existing isSimilarTo triples before inserting fresh ones."""
    import requests

    delete_q = f"""
    DELETE WHERE {{
      ?s <{ONTOLOGY_NS}isSimilarTo> ?o .
    }}
    """
    try:
        r = requests.post(
            f"{FUSEKI_URL}/update",
            data={"update": delete_q},
            timeout=10,
        )
        r.raise_for_status()
        return True
    except Exception as exc:
        print(f"[WARN] Could not clear old triples: {exc}")
        return False


def insert_into_fuseki(results: dict[str, list[dict]]) -> int:
    """
    Insert isSimilarTo triples into Fuseki.
    Returns the number of triples inserted.
    """
    import requests

    clear_old_similarity_triples()

    query = build_insert_query(results)
    try:
        r = requests.post(
            f"{FUSEKI_URL}/update",
            data={"update": query},
            timeout=15,
        )
        r.raise_for_status()
    except requests.exceptions.ConnectionError:
        print("[ERROR] Fuseki not running. Start with: bash fuseki/start_fuseki.sh")
        return 0
    except Exception as exc:
        print(f"[ERROR] Fuseki insert failed: {exc}")
        return 0

    # Count inserted
    n_triples = sum(len(v) for v in results.values())
    return n_triples


def verify_fuseki(results: dict[str, list[dict]]) -> None:
    """Run a SPARQL SELECT to verify the triples are in Fuseki."""
    import requests

    query = f"""
    PREFIX tkg: <{ONTOLOGY_NS}>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

    SELECT ?src ?tgt WHERE {{
      ?src tkg:isSimilarTo ?tgt .
    }}
    ORDER BY ?src ?tgt
    LIMIT 20
    """
    try:
        r = requests.post(
            f"{FUSEKI_URL}/sparql",
            data={"query": query},
            headers={"Accept": "application/sparql-results+json"},
            timeout=10,
        )
        r.raise_for_status()
        bindings = r.json()["results"]["bindings"]
        print(f"\n  Verified: {len(bindings)} isSimilarTo triples found in Fuseki")
    except Exception as exc:
        print(f"[WARN] Verification query failed: {exc}")


# ── Save similarity table as JSON ─────────────────────────────────────────────

def save_similarity_table(
    results: dict[str, list[dict]],
    label_map: dict[str, str],
) -> None:
    out = []
    for src_iri, neighbours in results.items():
        out.append({
            "region": src_iri,
            "label":  label_map.get(src_iri, src_iri),
            "similar": neighbours,
        })
    path = EMB_DIR / "similarity_table.json"
    path.write_text(json.dumps(out, indent=2))
    print(f"\nSaved similarity table → {path.relative_to(ROOT)}")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--top-k",     type=int,  default=5)
    parser.add_argument("--no-fuseki", action="store_true")
    args = parser.parse_args()

    print("=" * 65)
    print("TourismKG Austria — Similarity materialisation (LO1 / LO12)")
    print("=" * 65)

    entity_embs, entity_to_id, label_map = load_embeddings()
    print(f"Loaded embeddings: {entity_embs.shape[0]} entities × {entity_embs.shape[1]} dims")

    results = compute_top_k(entity_embs, entity_to_id, label_map, top_k=args.top_k)
    print_results(results, label_map)

    save_similarity_table(results, label_map)

    if args.no_fuseki:
        print("\n--no-fuseki flag set — skipping Fuseki insert.")
    else:
        print("\nInserting isSimilarTo triples into Fuseki …")
        n = insert_into_fuseki(results)
        if n > 0:
            print(f"  Inserted {n} similarity triples")
            verify_fuseki(results)
        else:
            print("  No triples inserted (Fuseki unavailable)")
            print("  Re-run without --no-fuseki once Fuseki is running.")


if __name__ == "__main__":
    main()
