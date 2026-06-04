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
            "CREATE CONSTRAINT sync_root_name IF NOT EXISTS FOR (s:SyncRoot) REQUIRE s.name IS UNIQUE",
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

    def get_page_last_edited_times(self) -> dict[str, str | None]:
        with self.driver.session(database=self.settings.neo4j_database) as session:
            result = session.run(
                """
                MATCH (p:Page)
                RETURN p.id AS id, p.last_edited_time AS last_edited_time
                """
            )
            return {
                record["id"]: record["last_edited_time"]
                for record in result
                if record["id"]
            }

    def get_sync_root_page_id(self, name: str = "default") -> str | None:
        with self.driver.session(database=self.settings.neo4j_database) as session:
            record = session.run(
                """
                MATCH (s:SyncRoot {name: $name})
                RETURN s.root_page_id AS root_page_id
                """,
                name=name,
            ).single()
            return record["root_page_id"] if record else None

    def upsert_sync_root(
        self,
        root_page_id: str | None,
        name: str = "default",
        exported_at: str | None = None,
    ) -> None:
        if not root_page_id:
            return
        with self.driver.session(database=self.settings.neo4j_database) as session:
            session.run(
                """
                MERGE (s:SyncRoot {name: $name})
                SET s.root_page_id = $root_page_id,
                    s.exported_at = $exported_at,
                    s.kind_ko = '동기화_기준',
                    s.display_name_ko = '동기화 기준: ' + $root_page_id
                """,
                name=name,
                root_page_id=root_page_id,
                exported_at=exported_at,
            )

    def upsert_export(
        self,
        export: NotionExport,
        embed: bool = True,
        replace_pages: bool = False,
    ) -> None:
        self.upsert_sync_root(export.meta.root_page_id, exported_at=export.meta.exported_at)
        if not export.pages:
            return
        embeddings = build_embeddings(self.settings) if embed else None
        with self.driver.session(database=self.settings.neo4j_database) as session:
            for page in export.pages:
                if replace_pages:
                    self._delete_page_contents(session, page.id)
                self._upsert_page(session, page)
                for linked_page_id in page.links_to:
                    session.run(
                        """
                        MATCH (p:Page {id: $page_id})
                        MERGE (target:Page {id: $linked_page_id})
                        SET target:`페이지`,
                            target.kind_ko = '페이지',
                            target.display_name_ko = coalesce(target.title, target.id)
                        MERGE (p)-[r:LINKS_TO]->(target)
                        SET r.type_ko = '링크'
                        """,
                        page_id=page.id,
                        linked_page_id=linked_page_id,
                    )
                for tag in page.tags:
                    session.run(
                        """
                        MATCH (p:Page {id: $page_id})
                        MERGE (t:Tag {name: $tag})
                        SET t:`태그`,
                            t.kind_ko = '태그',
                            t.display_name_ko = t.name
                        MERGE (p)-[r:TAGGED]->(t)
                        SET r.type_ko = '태그됨'
                        """,
                        page_id=page.id,
                        tag=tag,
                    )
                for block in page.blocks:
                    session.run(
                        """
                        MATCH (p:Page {id: $page_id})
                        MERGE (b:Block {id: $block_id})
                        SET b:`블록`,
                            b.kind_ko = '블록',
                            b.type = $type,
                            b.text = $text
                        SET b.display_name_ko = coalesce(left(b.text, 80), b.id)
                        MERGE (p)-[r:CONTAINS]->(b)
                        SET r.type_ko = '포함'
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
                            SET c:`청크`,
                                c.kind_ko = '청크',
                                c.text = $text,
                                c.page_id = $page_id,
                                c.block_id = $block_id,
                                c.embedding = $embedding
                            SET c.display_name_ko = coalesce(left(c.text, 80), c.id)
                            MERGE (b)-[r:HAS_CHUNK]->(c)
                            SET r.type_ko = '청크_보유'
                            """,
                            block_id=block.id,
                            chunk_id=chunk_id,
                            text=chunk,
                            page_id=page.id,
                            embedding=embedding,
                        )

    def _delete_page_contents(self, session, page_id: str) -> None:
        session.run(
            """
            MATCH (p:Page {id: $page_id})
            OPTIONAL MATCH (p)-[contains:CONTAINS]->(b:Block)
            OPTIONAL MATCH (b)-[has_chunk:HAS_CHUNK]->(c:Chunk)
            DELETE has_chunk, c, contains, b
            """,
            page_id=page_id,
        )
        session.run(
            """
            MATCH (p:Page {id: $page_id})
            OPTIONAL MATCH (p)-[outgoing:LINKS_TO|TAGGED]->()
            DELETE outgoing
            """,
            page_id=page_id,
        )

    def _upsert_page(self, session, page: NotionPage) -> None:
        session.run(
            """
            MERGE (p:Page {id: $id})
            SET p:`페이지`,
                p.kind_ko = '페이지',
                p.title = $title,
                p.url = $url,
                p.last_edited_time = $last_edited_time
            SET p.display_name_ko = coalesce(p.title, p.id)
            """,
            id=page.id,
            title=page.title,
            url=page.url,
            last_edited_time=page.last_edited_time,
        )
