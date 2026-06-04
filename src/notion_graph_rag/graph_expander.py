from neo4j import GraphDatabase

from notion_graph_rag.config import Settings


def expand_chunk_context(settings: Settings, chunk_ids: list[str]) -> list[dict]:
    if not chunk_ids:
        return []

    driver = GraphDatabase.driver(
        settings.neo4j_uri,
        auth=(settings.neo4j_username, settings.neo4j_password),
    )
    try:
        with driver.session(database=settings.neo4j_database) as session:
            result = session.run(
                """
                MATCH (c:Chunk)
                WHERE c.id IN $chunk_ids
                OPTIONAL MATCH (b:Block)-[:HAS_CHUNK]->(c)
                OPTIONAL MATCH (p:Page)-[:CONTAINS]->(b)
                OPTIONAL MATCH (p)-[:TAGGED]->(tag:Tag)
                OPTIONAL MATCH (p)-[:LINKS_TO]->(linked:Page)
                OPTIONAL MATCH (p)-[:CONTAINS]->(page_block:Block)
                RETURN
                  c.id AS chunk_id,
                  p.id AS page_id,
                  p.title AS page_title,
                  p.url AS page_url,
                  collect(DISTINCT tag.name) AS tags,
                  collect(DISTINCT {id: linked.id, title: linked.title}) AS linked_pages,
                  collect(DISTINCT page_block.text) AS page_blocks
                """,
                chunk_ids=chunk_ids,
            )
            return [dict(record) for record in result]
    finally:
        driver.close()
