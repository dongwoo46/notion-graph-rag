#!/usr/bin/env python
from neo4j import GraphDatabase

from notion_graph_rag.config import load_settings


def main() -> None:
    settings = load_settings()
    driver = GraphDatabase.driver(
        settings.neo4j_uri,
        auth=(settings.neo4j_username, settings.neo4j_password),
    )
    try:
        with driver.session(database=settings.neo4j_database) as session:
            session.run("MATCH (n) DETACH DELETE n")
            session.run("DROP INDEX chunk_embedding IF EXISTS")
        print("Cleared all Neo4j nodes, relationships, and vector index.")
    finally:
        driver.close()


if __name__ == "__main__":
    main()
