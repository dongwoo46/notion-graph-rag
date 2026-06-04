#!/usr/bin/env python
import argparse

from notion_graph_rag.config import load_settings
from notion_graph_rag.formatting import format_context
from notion_graph_rag.graph_expander import expand_chunk_context
from notion_graph_rag.retriever import retrieve


def main() -> None:
    parser = argparse.ArgumentParser(description="Retrieve Notion graph context for a question.")
    parser.add_argument("question")
    parser.add_argument("-k", type=int, default=6)
    args = parser.parse_args()

    settings = load_settings()
    docs = retrieve(args.question, settings=settings, k=args.k)
    chunk_ids = [doc.metadata.get("id") for doc in docs if doc.metadata.get("id")]
    graph_context = expand_chunk_context(settings, chunk_ids)
    print(format_context(args.question, docs, graph_context=graph_context))


if __name__ == "__main__":
    main()
