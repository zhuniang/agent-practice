from dataclasses import dataclass, field
from rag.chunker import Chunk
from numpy.typing import NDArray
from sentence_transformers import SentenceTransformer

@dataclass
class Embedder:
    embed_api_key: str | None = None
    embed_base_url: str | None = None
    model_name: str = "BAAI/bge-base-zh-v1.5"
    batch_size: int = 32
    def __post_init__(self):
        self._model = SentenceTransformer(self.model_name)

    def embed(self, contents: list[str]) -> NDArray:
        return self._model.encode(contents, normalize_embeddings=True, batch_size=self.batch_size)


