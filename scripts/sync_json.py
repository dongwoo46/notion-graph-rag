#!/usr/bin/env python
import argparse
import json
from pathlib import Path

from notion_graph_rag.config import load_settings
from notion_graph_rag.graph_store import GraphStore
from notion_graph_rag.models import NotionExport


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync a Notion JSON export into Neo4j.")
    parser.add_argument("input", type=Path, help="Path to a JSON file matching NotionExport.")
    parser.add_argument("--no-embed", action="store_true", help="Skip embedding generation.")
    args = parser.parse_args()

    payload = json.loads(args.input.read_text())
    export = NotionExport.model_validate(payload)
    settings = load_settings()

    store = GraphStore(settings)
    try:
        store.verify_connection()
        store.ensure_constraints()
        if not args.no_embed:
            store.ensure_vector_index()
        store.upsert_export(export, embed=not args.no_embed)
    finally:
        store.close()


if __name__ == "__main__":
    main()
