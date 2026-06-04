import math
import re
from hashlib import blake2b

from langchain_core.embeddings import Embeddings

from notion_graph_rag.config import Settings


class HashEmbeddings(Embeddings):
    """Deterministic local embeddings for zero-API prototype retrieval."""

    def __init__(self, dimensions: int):
        self.dimensions = dimensions

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_query(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        tokens = re.findall(r"[\w가-힣]+", text.lower())
        for token in tokens:
            digest = blake2b(token.encode("utf-8"), digest_size=8).digest()
            bucket = int.from_bytes(digest[:4], "big") % self.dimensions
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[bucket] += sign

        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0:
            return vector
        return [value / norm for value in vector]


def build_embeddings(settings: Settings) -> Embeddings:
    provider = settings.embedding_provider.lower()
    if provider == "hash":
        return HashEmbeddings(settings.embedding_dimensions)

    if provider in {"sentence-transformers", "sentence_transformers"}:
        try:
            from langchain_core.embeddings import Embeddings
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RuntimeError(
                "sentence-transformers embeddings require sentence-transformers. "
                "Install it with: "
                '.venv/bin/python -m pip install -e ".[sentence-transformers,dev]"'
            ) from exc

        class SentenceTransformerEmbeddings(Embeddings):
            def __init__(self, model_name: str):
                self.model = SentenceTransformer(model_name)

            def embed_documents(self, texts: list[str]) -> list[list[float]]:
                return self.model.encode(texts, normalize_embeddings=True).tolist()

            def embed_query(self, text: str) -> list[float]:
                return self.model.encode(text, normalize_embeddings=True).tolist()

        return SentenceTransformerEmbeddings(settings.embedding_model)

    if provider == "ollama":
        try:
            from langchain_ollama import OllamaEmbeddings
        except ImportError as exc:
            raise RuntimeError(
                "Ollama embeddings require langchain-ollama. "
                'Install it with: .venv/bin/python -m pip install -e ".[ollama,dev]"'
            ) from exc
        return OllamaEmbeddings(
            model=settings.embedding_model,
            base_url=settings.ollama_base_url,
        )

    raise ValueError(f"Unsupported EMBEDDING_PROVIDER: {settings.embedding_provider}")
