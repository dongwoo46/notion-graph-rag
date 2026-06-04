#!/usr/bin/env python
import argparse
from datetime import UTC, datetime

from dotenv import load_dotenv

from notion_graph_rag.config import load_settings
from notion_graph_rag.graph_store import GraphStore


DEFAULT_ROOT_PAGE_ID = "3301a1c96f96808a9e9cc54a9d485d35"


def compact_id(value: str) -> str:
    return value.replace("-", "")


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Record the Notion sync root in Neo4j.")
    parser.add_argument("--root-page-id", default=DEFAULT_ROOT_PAGE_ID)
    args = parser.parse_args()

    settings = load_settings()
    store = GraphStore(settings)
    try:
        store.verify_connection()
        store.ensure_constraints()
        root_page_id = compact_id(args.root_page_id)
        store.upsert_sync_root(root_page_id, exported_at=datetime.now(UTC).isoformat())
        print(f"Recorded SyncRoot root_page_id={root_page_id}")
    finally:
        store.close()


if __name__ == "__main__":
    main()
