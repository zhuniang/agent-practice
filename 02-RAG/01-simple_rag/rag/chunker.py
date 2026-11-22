"""
离线流水线 Step 2：结构化分块（Chunking）
策略：固定窗口 + 重叠（overlap），保留来源元数据
"""
from dataclasses import dataclass, field
from .document_parser import Document
import uuid
@dataclass
class Chunk:
    """文本块，携带溯源信息"""
    text: str
    source: str
    chunk_id: str
    metadata: str = field(default_factory=dict)

@dataclass
class TextChunker:
    """
    滑动窗口分块器
    chunk_size: 每块目标字符数
    overlap: 相邻块重叠字符数（保持上下文连贯性）
    """
    chunk_size: int = 500
    overlap: int = 100

    def split(self, doc: Document):
        text = doc.content
        chunks: list[Chunk] = []
        start = 0
        idx = 0

        while start < len(text):
            end = start + self.chunk_size

            #尽量在句子/段落边界截断，避免截断句子中间
            if end < len(text):
                end = self._find_boundary(text, end)

            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append(
                    Chunk(
                        text=chunk_text,
                        source=doc.source,
                        chunk_id=str(uuid.uuid4()),
                        metadata={**doc.metadata, "chunk_index": idx}
                    )
                )
                idx += 1
            # 下一块起点往回退 overlap 个字符
            start = end - self.overlap if end - self.overlap > start else end

        return chunks

    def _find_boundary(self, text: str, pos: int) -> int:
        """从pos往前找最近的句子/段落边界"""
        for sep in ("\n\n", "\n", ".", "。", "!", "?", "？", "！"):
            idx = text.rfind(sep, pos-100, pos)
            if idx != -1:
                return idx
        return pos