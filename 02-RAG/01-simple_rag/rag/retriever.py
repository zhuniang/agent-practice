"""
在线问答 Step 1：检索器
向量相似度 Top-K 检索 + 可选 MMR 去冗余
"""
from dataclasses import dataclass, Field
from rag.embedder import Embedder
from rag.vector_store import VectorStore
from rag.chunker import Chunk
@dataclass
class Retriever:
    """
    检索器：将用户 query 转为向量，从 VectorStore 中取回最相关 chunks
    use_mmr    : 是否使用 MMR（最大边际相关）去冗余，平衡相关性与多样性
    mmr_lambda : MMR 中相关性权重，1.0 = 纯相关性，0.0 = 纯多样性
    """
    embedder: Embedder
    vector_store: VectorStore
    top_k: int = 5
    use_mmr: bool = False
    mmr_lambda: float = 0.7

    def retrieve(self, query: str) -> list[tuple[float, Chunk]]:
        """返回 [(score, Chunk), ...] 按相关性降序"""
        query_vector = self.embedder.embed_one(query)
        # 如果启用 MMR，先取更多候选再筛选
        fetch_k = self.top_k * 3 if self.use_mmr else self.top_k
        candidates = self.vector_store.search(query_vector, top_k=fetch_k)

        if self.use_mmr and len(candidates) > self.top_k:
            candidates = self._mmr(query_vector, candidates)
        return candidates

    def _mmr(self, query_vector: list[float],
            candidates: list[tuple[float, Chunk]]) -> list[tuple[float, Chunk]]:
        """贪心 MMR：每轮从剩余候选里挑 λ·rel − (1−λ)·max_sim 最大的一条。"""
        import numpy as np
        import faiss

        n = len(candidates)
        if n == 0:
            return []
        k = min(self.top_k, n)


        # ① 向量与候选按下标一一对齐；相似度矩阵只算一次
        vectors = np.asarray(self.embedder.embed([c.text for _, c in candidates]),
                            dtype="float32")
        faiss.normalize_L2(vectors)                  # 单位化，内积 = 余弦
        sim = vectors @ vectors.T                    # (n, n)

        # ② 负余弦 = 零冗余，避免"越不像越加分"
        np.clip(sim, 0.0, None, out=sim)

        # ③ 相关性已是余弦，不再缩放
        rel = np.asarray([s for s, _ in candidates], dtype="float32")

        np.clip(rel, 0.0, None, out=rel)
        
        picked: list[int] = []
        while len(picked) < k:
            if not picked:
                # ④ 首轮没有可撞的，直接取最相关；顺带让 λ=0 也有确定结果
                best_i = int(np.argmax(rel))
            else:
                div = sim[:, picked].max(axis=1)     # 每条与"最像的已选"的余弦
                score = self.mmr_lambda * rel - (1.0 - self.mmr_lambda) * div
                score[picked] = -np.inf              # ⑤ 已选退出竞争
                best_i = int(np.argmax(score))
            picked.append(best_i)

        # ⑥ 按选择顺序返回原始 (score, Chunk)
        return [candidates[i] for i in picked]

        
