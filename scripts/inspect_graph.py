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
            nodes = list(
                session.run(
                    """
                    MATCH (n)
                    RETURN labels(n) AS labels, count(*) AS count
                    ORDER BY labels
                    """
                )
            )
            relationships = list(
                session.run(
                    """
                    MATCH ()-[r]->()
                    RETURN type(r) AS type, count(*) AS count
                    ORDER BY type
                    """
                )
            )

        print("NODES")
        for record in nodes:
            print(f"{record['labels']}: {record['count']}")

        print("RELATIONSHIPS")
        for record in relationships:
            print(f"{record['type']}: {record['count']}")
    finally:
        driver.close()


if __name__ == "__main__":
    main()

