from dataclasses import dataclass, field
from numpy.typing import NDArray
from rag.chunker import Chunk
from faiss import IndexFlatIP, normalize_L2, write_index, read_index
@dataclass
class VectorStore:
    dim: int = 0
    faiss_index = None # FAISS 索引库
    _chunks: list[Chunk] = field(default_factory=list)
    index_path: str  = "./index"
    def __post_init__(self):
        from pathlib import Path
        self.index_path = Path(self.index_path)
        self.index_path.mkdir(parents=True, exist_ok=True)

    def add(self, embeddings: NDArray, chunks: list[Chunk]) -> None:
        """添加索引

        Returns:
            bool: _description_
        """
        try:

            if not self.dim:
                self.dim = embeddings.shape[1]
            if not self.faiss_index:
                self.faiss_index = IndexFlatIP(self.dim)
            normalize_L2(embeddings)
            self.faiss_index.add(embeddings)
            self._chunks.extend(chunks)

            print(f"已添加{len(chunks)}个chunks和embeddings")
        except Exception as e:
            print(f"添加索引失败：{e}")

    def load(self,) -> bool:
        """从磁盘读取索引和切片"""
        import pickle, json
        index_file = self.index_path/"faiss.index"
        chunks_file = self.index_path/"chunks.pkl"
        meta_file = self.index_path/"meta.json"
        if not (index_file.exists() and chunks_file.exists() and meta_file.exists()):
            return False
        self.faiss_index = read_index(str(index_file))

        with open(chunks_file, "rb") as f:
            self._chunks = pickle.load(f)
        with open(meta_file, "r", encoding="utf-8") as f:
            self.dim = json.load(f).get("dim", 0)

        if self.faiss_index and self._chunks and self.dim:
            print(f"[Vectorstore] 加载成功，共{len(self._chunks)}个块")
            return True
        return False

    def query(self, question_embedding: NDArray, top_k: int) -> tuple[NDArray, list[Chunk]]:
        """从faiss检索库中检索余弦相似度最高的top_k个切块"""
        if not self.faiss_index:
            raise ValueError("faiss索引库未加载成功")
        top_k = min(top_k, self.faiss_index.ntotal)
        cosine_similarity, rank =self.faiss_index.search(question_embedding, top_k)
        best_cosine_similarity: NDArray = cosine_similarity[0]
        best_rank: NDArray = rank[0]
        return best_cosine_similarity, [ self._chunks[idx] for idx in best_rank if idx >= 0]
        

    def save(self,) -> None:
        """持久化，存到磁盘

        Args:
            save_path (str): _description_

        Returns:
            bool: _description_
        """
        import pickle, json
        if not self.faiss_index:
            return
        write_index(self.faiss_index, str(self.index_path/"faiss.index"))
        with open(self.index_path/"chunks.pkl", "wb", ) as f:
            pickle.dump(self._chunks, f)
        with open(self.index_path/"meta.json", "w", encoding="utf-8", ) as f:
            json.dump({"dim": self.dim, "total": len(self._chunks)}, f)
        print(f"[VectorStore] 索引已保存至 {self.index_path}")


    def get_chunks(self) -> None:
        """获取所有切片
        """
        if not self._chunks:
            print("暂无切片")
        for i, chunk in enumerate(self._chunks, 1):
            print(f"第{i}条 {chunk.content}\n")
    @property
    def ntotal(self):
        return len(self._chunks)