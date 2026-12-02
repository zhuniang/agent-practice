from dataclasses import dataclass, field
from rag.chunker import Chunk
from rag.embedder import Embedder
from rag.vector_store import VectorStore
import numpy as np
from numpy.typing import NDArray
@dataclass
class Retriever:
    top_k: int = 3
    use_mmr: bool = True
    mmr_lambda: float = 0.7
    def retrieve(self, question: str, embedder: Embedder, vector_store: VectorStore) -> list[Chunk]:

        question_embedding = embedder.embed([question])
        k = self.top_k * 3 if self.use_mmr else self.top_k
        k = min(k, vector_store.ntotal) 
        question_similarity, chunks = vector_store.query(question_embedding=question_embedding, top_k=k)
        result_chunks = self._mmr(embedder=embedder, chunks=chunks, question_similarity=question_similarity) if self.use_mmr else chunks
        return result_chunks

    def _mmr(self,embedder: Embedder, chunks: list[Chunk], question_similarity: NDArray) -> list[Chunk]:
        #mmr_lambda * question_similarity - (1 - mmr_lambda) * max(cosine_similarity(this_vector, selected))
     
        candidate_embeddings = embedder.embed([chunk.content for chunk in chunks])
        mutual_cosine_similarity = candidate_embeddings @ candidate_embeddings.T
        np.clip(mutual_cosine_similarity, 0.0, None, out=mutual_cosine_similarity)
        selected = []
        while len(selected) < self.top_k:
            if not selected:
                mmr_idx = int(np.argmax(question_similarity))
                selected.append(mmr_idx)
            else:
                selected_cosine_similarity = mutual_cosine_similarity[:,selected].max(axis=1)
                mmr_sorce = self.mmr_lambda * question_similarity  - (1 - self.mmr_lambda) * selected_cosine_similarity
                mmr_sorce[selected] = -np.inf
                mmr_idx = np.argmax(mmr_sorce)
                selected.append(mmr_idx)

        return [chunks[i] for i in selected]
                
