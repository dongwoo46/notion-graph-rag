#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

PYTHON_BIN="${PYTHON_BIN:-.venv/bin/python}"
MAX_PAGES="${MAX_PAGES:-500}"
OUTPUT_DIR="${OUTPUT_DIR:-exports/daily}"
STAMP="$(date +%Y%m%d_%H%M%S)"
OUTPUT_FILE="${OUTPUT_FILE:-$OUTPUT_DIR/full_discovery_$STAMP.json}"

mkdir -p "$OUTPUT_DIR"

echo "Exporting Notion discovery from Neo4j SyncRoot..."
"$PYTHON_BIN" scripts/export_app_planning_project.py \
  --use-neo4j-sync-root \
  --max-pages "$MAX_PAGES" \
  --output "$OUTPUT_FILE"

echo "Syncing new or changed pages into Neo4j..."
"$PYTHON_BIN" scripts/sync_json.py "$OUTPUT_FILE" \
  --only-changed \
  --replace-pages

echo "Applying Korean Neo4j Browser labels..."
"$PYTHON_BIN" scripts/apply_korean_graph_labels.py

echo "Done. Export written to $OUTPUT_FILE"
