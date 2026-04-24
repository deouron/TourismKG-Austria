# TourismKG Austria — Pipeline Makefile
#
# Usage:
#   make run_all        — full pipeline: clean → load → rules → embeddings
#   make clean_data     — run validation and cleaning only
#   make load_kg        — generate Turtle and load into Fuseki
#   make run_rules      — apply SPARQL CONSTRUCT rules
#   make embeddings     — train embeddings and compute similar regions
#   make evolve MONTH=data/raw/new_month.csv  — ingest new month
#   make test           — run unit tests
#   make fuseki_start   — start Fuseki server
#   make fuseki_stop    — stop Fuseki server

PYTHON   := .venv/bin/python
FUSEKI_DIR := fuseki/apache-jena-fuseki-5.3.0
DATASET  := tourism

.PHONY: run_all clean_data load_kg run_rules embeddings evolve test \
        fuseki_start fuseki_stop setup

# ── Full pipeline ────────────────────────────────────────────────────────────
run_all: clean_data load_kg run_rules embeddings
	@echo ""
	@echo "✓  Full pipeline complete."
	@echo "   SPARQL endpoint: http://localhost:3030/$(DATASET)/sparql"
	@echo "   Fuseki UI:       http://localhost:3030"

# ── Individual steps ─────────────────────────────────────────────────────────
clean_data:
	@echo "── ETL Step 1: Clean & validate ──"
	$(PYTHON) etl/clean.py

load_kg:
	@echo "── ETL Step 2: Generate Turtle & load into Fuseki ──"
	$(PYTHON) etl/load_kg.py

run_rules:
	@echo "── Rules: Apply SPARQL CONSTRUCT rules ──"
	$(PYTHON) rules/apply_rules.py

embeddings:
	@echo "── Embeddings: Train and compute similar regions ──"
	$(PYTHON) embeddings/train_embeddings.py
	$(PYTHON) embeddings/similar_regions.py

evolve:
	@echo "── Evolution: Ingest new month ──"
	$(PYTHON) evolution/update_kg.py --input $(MONTH)

test:
	@echo "── Tests ──"
	$(PYTHON) -m pytest tests/ -v

# ── Fuseki ────────────────────────────────────────────────────────────────────
fuseki_start:
	@echo "Starting Fuseki on port 3030 (dataset: $(DATASET)) ..."
	@cd $(FUSEKI_DIR) && \
	  java -jar fuseki-server.jar --update --mem /$(DATASET) &
	@sleep 2
	@echo "Fuseki running at http://localhost:3030"

fuseki_stop:
	@echo "Stopping Fuseki ..."
	@pkill -f "fuseki-server.jar" || echo "Fuseki not running"

# ── Setup ────────────────────────────────────────────────────────────────────
setup:
	python3 -m venv .venv
	.venv/bin/pip install -r requirements.txt -q
	@echo "Virtual environment ready."
