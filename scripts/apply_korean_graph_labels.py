#!/usr/bin/env python
from neo4j import GraphDatabase

from notion_graph_rag.config import load_settings


NODE_QUERIES = [
    """
    MATCH (n:Page)
    SET n:`페이지`,
        n.kind_ko = '페이지',
        n.display_name_ko = coalesce(n.title, n.id)
    RETURN count(n) AS count
    """,
    """
    MATCH (n:Block)
    SET n:`블록`,
        n.kind_ko = '블록',
        n.display_name_ko = coalesce(left(n.text, 80), n.id)
    RETURN count(n) AS count
    """,
    """
    MATCH (n:Chunk)
    SET n:`청크`,
        n.kind_ko = '청크',
        n.display_name_ko = coalesce(left(n.text, 80), n.id)
    RETURN count(n) AS count
    """,
    """
    MATCH (n:Tag)
    SET n:`태그`,
        n.kind_ko = '태그',
        n.display_name_ko = n.name
    RETURN count(n) AS count
    """,
]

RELATIONSHIP_QUERIES = [
    ("CONTAINS", "포함"),
    ("HAS_CHUNK", "청크_보유"),
    ("LINKS_TO", "링크"),
    ("TAGGED", "태그됨"),
]


def main() -> None:
    settings = load_settings()
    driver = GraphDatabase.driver(
        settings.neo4j_uri,
        auth=(settings.neo4j_username, settings.neo4j_password),
    )
    try:
        with driver.session(database=settings.neo4j_database) as session:
            print("NODES")
            for query in NODE_QUERIES:
                record = session.run(query).single()
                print(record["count"])

            print("RELATIONSHIPS")
            for relationship_type, korean_type in RELATIONSHIP_QUERIES:
                record = session.run(
                    f"""
                    MATCH ()-[r:{relationship_type}]->()
                    SET r.type_ko = $korean_type
                    RETURN count(r) AS count
                    """,
                    korean_type=korean_type,
                ).single()
                print(f"{relationship_type} -> {korean_type}: {record['count']}")
    finally:
        driver.close()


if __name__ == "__main__":
    main()
