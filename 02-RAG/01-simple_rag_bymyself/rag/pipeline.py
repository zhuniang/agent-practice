from dataclasses import dataclass
from rag.document_parser import DocumentParser
from rag.chunker import TextChunker
from rag.embedder import Embedder
from rag.vector_store import VectorStore
from rag.retriever import Retriever
from rag.generator import Generator
from pathlib import Path

@dataclass
class RAGPipeline:
    chunk_size: int = 250
    over_lap: int = 100
    model_name: str = "BAAI/bge-base-zh-v1.5"
    batch_size: int = 32
    index_path: str  = "./index"
    top_k: int = 3
    use_mmr: bool = True
    mmr_lambda: float = 0.7
    llm_api_key: str | None = None

    def __post_init__(self):
        from dotenv import load_dotenv
        import os
        env_path = Path(__file__).parents[3]
        load_dotenv(env_path/".env")
        self.llm_api_key = os.environ.get("API_KEY")
        self._documentparser = DocumentParser()
        self.textchunker = TextChunker(chunk_size=self.chunk_size, over_lap=self.over_lap)
        self.embedder = Embedder()
        self.vectorstore = VectorStore(index_path = self.index_path)
        self.retriever = Retriever(use_mmr=self.use_mmr, top_k=self.top_k)
        self.generator = Generator(llm_api_key=self.llm_api_key)

    def build_index(self, dir_path: str, force_rebuild: bool = False):
        """文档解析->文档切片->embedding->vectorstore"""
        dir_path = Path(dir_path)
        suffix_permit = [".md", ".txt", ".pdf"]
        chunks = []
        for suffix in suffix_permit:
            for file_path in dir_path.rglob("*"+suffix):
                doc = self._documentparser.parse(str(file_path))
                chunks.extend(self.textchunker.split(doc))
        if force_rebuild or not self.vectorstore.load():
            embeddings = self.embedder.embed([chunk.content for chunk in chunks])
            self.vectorstore.add(embeddings, chunks)
            self.vectorstore.save()

        # print(self.vectorstore)
    def ask(self,question: str) -> str:
        chunks = self.retriever.retrieve(question=question, embedder=self.embedder, vector_store=self.vectorstore)
        print(f"「pipeline」检索到{len(chunks)}个相关块")
        print("\n\n".join([chunk.content.replace("\n", "") for chunk in chunks]))
        resp = self.generator.generator(chunks,question)
        return resp

# if __name__ == "__main__":
#     from pathlib import Path
#     print(Path(__file__).parents[2])




