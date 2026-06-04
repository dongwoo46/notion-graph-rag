from langchain_core.documents import Document
from langchain_neo4j import Neo4jVector

from notion_graph_rag.config import Settings
from notion_graph_rag.embeddings import build_embeddings


def build_vector_store(settings: Settings) -> Neo4jVector:
    return Neo4jVector.from_existing_index(
        embedding=build_embeddings(settings),
        url=settings.neo4j_uri,
        username=settings.neo4j_username,
        password=settings.neo4j_password,
        database=settings.neo4j_database,
        index_name="chunk_embedding",
        node_label="Chunk",
        text_node_property="text",
        embedding_node_property="embedding",
        retrieval_query="""
        RETURN node.text AS text, score, {
          id: node.id,
          page_id: node.page_id,
          block_id: node.block_id
        } AS metadata
        """,
    )


def retrieve(question: str, settings: Settings, k: int = 6) -> list[Document]:
    vector_store = build_vector_store(settings)
    return vector_store.similarity_search(question, k=k)
