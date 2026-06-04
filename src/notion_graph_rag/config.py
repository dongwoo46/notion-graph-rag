import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    neo4j_uri: str
    neo4j_username: str
    neo4j_password: str
    neo4j_database: str
    embedding_provider: str
    embedding_model: str
    embedding_dimensions: int
    ollama_base_url: str


def load_settings() -> Settings:
    load_dotenv()
    return Settings(
        neo4j_uri=os.environ.get("NEO4J_URI", "bolt://localhost:7687"),
        neo4j_username=os.environ.get("NEO4J_USERNAME", "neo4j"),
        neo4j_password=os.environ.get("NEO4J_PASSWORD", "password"),
        neo4j_database=os.environ.get("NEO4J_DATABASE", "neo4j"),
        embedding_provider=os.environ.get("EMBEDDING_PROVIDER", "sentence-transformers"),
        embedding_model=os.environ.get(
            "EMBEDDING_MODEL",
            "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        ),
        embedding_dimensions=int(
            os.environ.get("EMBEDDING_DIMENSIONS")
            or os.environ.get("OPENAI_EMBEDDING_DIMENSIONS", "384")
        ),
        ollama_base_url=os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434"),
    )
