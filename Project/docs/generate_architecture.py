"""
Generate docs/architecture.png
Run: python docs/generate_architecture.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

fig, ax = plt.subplots(figsize=(16, 7))
ax.set_xlim(0, 16)
ax.set_ylim(0, 7)
ax.axis("off")
fig.patch.set_facecolor("#F8F9FA")

# ── colour palette ────────────────────────────────────────────────────────────
C_DATA   = "#BBDEFB"   # blue  — data layer
C_ETL    = "#C8E6C9"   # green — ETL
C_KG     = "#FFE0B2"   # orange — KG store
C_RULES  = "#F8BBD0"   # pink  — rules engine
C_EMBED  = "#E1BEE7"   # purple — embeddings
C_API    = "#B2EBF2"   # cyan  — API
C_CLIENT = "#FFF9C4"   # yellow — client
C_BORDER = "#455A64"

def box(ax, x, y, w, h, label, sublabel, color, fontsize=10):
    rect = FancyBboxPatch((x, y), w, h,
                          boxstyle="round,pad=0.08",
                          linewidth=1.5, edgecolor=C_BORDER,
                          facecolor=color, zorder=3)
    ax.add_patch(rect)
    ax.text(x + w/2, y + h/2 + 0.12, label,
            ha="center", va="center", fontsize=fontsize,
            fontweight="bold", color="#1A237E", zorder=4)
    if sublabel:
        ax.text(x + w/2, y + h/2 - 0.28, sublabel,
                ha="center", va="center", fontsize=8,
                color="#37474F", zorder=4)

def arrow(ax, x1, y1, x2, y2, label=""):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-|>", color=C_BORDER,
                                lw=1.8, mutation_scale=16),
                zorder=2)
    if label:
        mx, my = (x1+x2)/2, (y1+y2)/2
        ax.text(mx, my + 0.18, label, ha="center", va="bottom",
                fontsize=7.5, color="#546E7A",
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.8))

# ── Row 1 (y=4.8): Data Sources ───────────────────────────────────────────────
box(ax, 0.3, 4.8, 2.4, 1.2, "Statistik Austria", "CSV (OGD)\n2 datasets · 300k rows", C_DATA)
box(ax, 3.0, 4.8, 2.4, 1.2, "ETL Pipeline", "clean.py · load_kg.py\n9 quality checks", C_ETL)
box(ax, 5.7, 4.8, 2.4, 1.2, "Apache Jena\nFuseki", "Triple store\n9 791 base triples", C_KG)
box(ax, 8.4, 4.8, 2.4, 1.2, "Rules Engine", "rule_engine.py\n5 rules · 24 derived triples", C_RULES)
box(ax, 11.1, 4.8, 2.4, 1.2, "Embeddings", "PyKEEN\nTransE / RotatE (Step 4)", C_EMBED)

# ── Row 2 (y=2.4): Service + Client ──────────────────────────────────────────
box(ax, 5.7, 2.0, 2.4, 1.5, "FastAPI", "api.py · port 8000\n4 endpoints", C_API)
box(ax, 9.0, 2.0, 4.8, 1.5, "Clients", "demo.ipynb · /docs UI\nSPARQL Workbench", C_CLIENT)

# ── Arrows — data pipeline ────────────────────────────────────────────────────
arrow(ax, 2.7, 5.4, 3.0, 5.4, "download")
arrow(ax, 5.4, 5.4, 5.7, 5.4, "upload TTL")
arrow(ax, 8.1, 5.4, 8.4, 5.4, "SPARQL INSERT")
arrow(ax, 10.8, 5.4, 11.1, 5.4, "triples")

# ── Arrows — feedback loops ───────────────────────────────────────────────────
# Fuseki → FastAPI
arrow(ax, 6.9, 4.8, 6.9, 3.5, "SPARQL SELECT")
# Embeddings → FastAPI
arrow(ax, 11.7, 4.8, 8.1, 3.1, "isSimilarTo")
# FastAPI → Clients
arrow(ax, 8.1, 2.75, 9.0, 2.75, "JSON / REST")

# ── Legend ────────────────────────────────────────────────────────────────────
legend_items = [
    mpatches.Patch(color=C_DATA,   label="Data sources"),
    mpatches.Patch(color=C_ETL,    label="ETL (LO7)"),
    mpatches.Patch(color=C_KG,     label="KG store"),
    mpatches.Patch(color=C_RULES,  label="Rules / Explainability (LO2)"),
    mpatches.Patch(color=C_EMBED,  label="Embeddings / Similarity (LO1)"),
    mpatches.Patch(color=C_API,    label="Service API (LO11)"),
    mpatches.Patch(color=C_CLIENT, label="Clients / Demo (LO9)"),
]
ax.legend(handles=legend_items, loc="lower left", fontsize=8.5,
          framealpha=0.9, edgecolor=C_BORDER, ncol=2)

ax.set_title("TourismKG Austria — System Architecture",
             fontsize=14, fontweight="bold", color="#1A237E", pad=10)

plt.tight_layout()
out = "docs/architecture.png"
plt.savefig(out, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
print(f"Saved {out}")
