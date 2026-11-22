"""
RAG Pipeline 总装：离线流水线 + 在线问答的完整闭环
"""
from dataclasses import dataclass, field
from rag.chunker import TextChunker
from rag.embedder import Embedder
from rag.retriever import Retriever
from rag.generator import Generator
from rag.vector_store import VectorStore
from rag.document_parser import DocumentParser
from pathlib import Path

@dataclass
class RAGPipeline:
    llm_base_url: str = "https://api.deepseek.com"
    llm_api_key: str | None = None
    chunk_size: int = 500
    chunk_overlap: int = 100
    top_k: int = 5
    use_mmr: bool = True
    stream: bool = True
    llm_model: str = "deepseek-flash"
    index_path: str = "./index",

    def __post_init__(self):
        from dotenv import load_dotenv
        from pathlib import Path
        import os
        env_flie = Path(__file__).parents[3]
        load_dotenv(env_flie/".env")
        self.llm_api_key = os.environ.get("API_KEY")
        self.parser  = DocumentParser()
        self.chunker = TextChunker(chunk_size=self.chunk_size, overlap= self.chunk_overlap)
        self.embedder = Embedder()
        self.store = VectorStore(index_path=self.index_path)
        self.retriever = Retriever(
            embedder=self.embedder,
            vector_store=self.store,
            top_k=self.top_k,
            use_mmr=self.use_mmr
        )
        self.generator = Generator(api_key=self.llm_api_key, base_url=self.llm_base_url, model=self.llm_model)

    # ──────────────────────── 离线：构建索引 ────────────────────────

    def build_index(self, doc_dir: str, force_rebuild: bool =False) -> None:
        """扫描 doc_dir 下所有支持格式的文件，解析→分块→嵌入→写入索引

        Args:
            doc_dir (str): 文件目录
            force_rebuild (bool, optional): force_rebuild=False 时若已存在索引则跳过. Defaults to False.
        """

        if not force_rebuild and self.store.load():
            print(f"[Pipeline] 已加载现有索引（{self.store.total} 个块），跳过重建。")
            return 

        supported = {".pdf", ".docx", ".doc", ".html", ".htm", ".md", ".txt"}
        files = [
            p for p in Path(doc_dir).rglob("*") if p.suffix.lower() in supported
        ]

        if not files:
            raise FileNotFoundError(f"在{doc_dir}下未找到支持的文档文件。")

        print(f"[Pipeline] 发现 {len(files)} 个文件，开始构建索引...")

        all_chunks = []

        for file in files:
            print(f"  解析: {file.name}")
            doc = self.parser.parse(str(file))
            chunks = self.chunker.split(doc)
            all_chunks.extend(chunks)

        print(f"[Pipline] 共生成 {len(all_chunks)}个文本块，开始嵌入...")
        texts = [c.text for c in all_chunks]
        embeddings = self.embedder.embed(texts)

        self.store.add(all_chunks, embeddings)
        self.store.save()
        print("[Pipeline] 索引构建完成！")

    # ──────────────────────── 在线：问答 ────────────────────────
    def ask(self, question: str) -> str:
        """
        完整在线问答流程：
        Query → Embed → 向量检索 → 拼装 Prompt → DeepSeek 生成
        """
        print(f"\n[Pipeline] 问题：{question}")

        # 1. 检索
        retrieved = self.retriever.retrieve(question)
        print(f"[Pipeline] 检索到 {len(retrieved)} 个相关块：")
        for score, chunk in retrieved:
            preview = chunk.text[:80].replace('\n', ' ')
            print(f"  score={score:.3f} | {preview}...")



        # 2. 生成
        if self.stream:
            pass
        else :
            answer = self.generator.generate(question, retrieved)
            return answer