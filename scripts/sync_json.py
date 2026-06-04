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
    parser.add_argument(
        "--only-changed",
        action="store_true",
        help="Only sync pages whose last_edited_time differs from Neo4j.",
    )
    parser.add_argument(
        "--replace-pages",
        action="store_true",
        help="Replace existing blocks, chunks, and outgoing page relationships before upserting each page.",
    )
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
        if args.only_changed:
            stored_times = store.get_page_last_edited_times()
            original_count = len(export.pages)
            export.pages = [
                page
                for page in export.pages
                if stored_times.get(page.id) != page.last_edited_time
            ]
            print(f"Syncing {len(export.pages)} changed pages out of {original_count}.")
        store.upsert_export(
            export,
            embed=not args.no_embed,
            replace_pages=args.replace_pages,
        )
    finally:
        store.close()


if __name__ == "__main__":
    main()
