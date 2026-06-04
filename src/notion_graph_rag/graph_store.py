from neo4j import GraphDatabase

from notion_graph_rag.chunker import split_text
from notion_graph_rag.config import Settings
from notion_graph_rag.embeddings import build_embeddings
from notion_graph_rag.models import NotionExport, NotionPage


class GraphStore:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.driver = GraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_username, settings.neo4j_password),
        )

    def close(self) -> None:
        self.driver.close()

    def verify_connection(self) -> None:
        self.driver.verify_connectivity()

    def ensure_constraints(self) -> None:
        queries = [
            "CREATE CONSTRAINT page_id IF NOT EXISTS FOR (p:Page) REQUIRE p.id IS UNIQUE",
            "CREATE CONSTRAINT block_id IF NOT EXISTS FOR (b:Block) REQUIRE b.id IS UNIQUE",
            "CREATE CONSTRAINT chunk_id IF NOT EXISTS FOR (c:Chunk) REQUIRE c.id IS UNIQUE",
            "CREATE CONSTRAINT tag_name IF NOT EXISTS FOR (t:Tag) REQUIRE t.name IS UNIQUE",
        ]
        with self.driver.session(database=self.settings.neo4j_database) as session:
            for query in queries:
                session.run(query)

    def ensure_vector_index(self) -> None:
        with self.driver.session(database=self.settings.neo4j_database) as session:
            session.run(
                """
                CREATE VECTOR INDEX chunk_embedding IF NOT EXISTS
                FOR (c:Chunk) ON (c.embedding)
                OPTIONS {
                  indexConfig: {
                    `vector.dimensions`: $dimensions,
                    `vector.similarity_function`: 'cosine'
                  }
                }
                """,
                dimensions=self.settings.embedding_dimensions,
            )

    def upsert_export(self, export: NotionExport, embed: bool = True) -> None:
        embeddings = build_embeddings(self.settings) if embed else None
        with self.driver.session(database=self.settings.neo4j_database) as session:
            for page in export.pages:
                self._upsert_page(session, page)
                for linked_page_id in page.links_to:
                    session.run(
                        """
                        MATCH (p:Page {id: $page_id})
                        MERGE (target:Page {id: $linked_page_id})
                        MERGE (p)-[:LINKS_TO]->(target)
                        """,
                        page_id=page.id,
                        linked_page_id=linked_page_id,
                    )
                for tag in page.tags:
                    session.run(
                        """
                        MATCH (p:Page {id: $page_id})
                        MERGE (t:Tag {name: $tag})
                        MERGE (p)-[:TAGGED]->(t)
                        """,
                        page_id=page.id,
                        tag=tag,
                    )
                for block in page.blocks:
                    session.run(
                        """
                        MATCH (p:Page {id: $page_id})
                        MERGE (b:Block {id: $block_id})
                        SET b.type = $type,
                            b.text = $text
                        MERGE (p)-[:CONTAINS]->(b)
                        """,
                        page_id=page.id,
                        block_id=block.id,
                        type=block.type,
                        text=block.text,
                    )
                    chunks = split_text(block.text)
                    vectors = embeddings.embed_documents(chunks) if embeddings and chunks else []
                    for index, chunk in enumerate(chunks):
                        chunk_id = f"{block.id}:{index}"
                        embedding = vectors[index] if vectors else None
                        session.run(
                            """
                            MATCH (b:Block {id: $block_id})
                            MERGE (c:Chunk {id: $chunk_id})
                            SET c.text = $text,
                                c.page_id = $page_id,
                                c.block_id = $block_id,
                                c.embedding = $embedding
                            MERGE (b)-[:HAS_CHUNK]->(c)
                            """,
                            block_id=block.id,
                            chunk_id=chunk_id,
                            text=chunk,
                            page_id=page.id,
                            embedding=embedding,
                        )

    def _upsert_page(self, session, page: NotionPage) -> None:
        session.run(
            """
            MERGE (p:Page {id: $id})
            SET p.title = $title,
                p.url = $url,
                p.last_edited_time = $last_edited_time
            """,
            id=page.id,
            title=page.title,
            url=page.url,
            last_edited_time=page.last_edited_time,
        )
