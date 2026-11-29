from dataclasses import dataclass, field
from rag.document_parser import Document
@dataclass
class Chunk:
    content: str
    chunk_id: str
    source: str
    metadata: dict = field(default_factory=dict)

@dataclass
class TextChunker:
    chunk_size: int = 250
    over_lap: int = 100

    def split(self, doc: Document) -> list[Chunk]:
        import uuid
        start, end, cnt = 0, 0, 0
        content = doc.content
        all_chunks = []
        while start < len(content):
            end = min(start + self.chunk_size, len(content))
            if end < len(content):
                end = self._find_boundary(end, content)

            chunk = Chunk(
                content=content[start:end].strip(),
                chunk_id=uuid.uuid4(),
                source=doc.source,
                metadata={**doc.metadata, "chunk_idx": cnt}
            )
            start = start + self.chunk_size - self.over_lap if start + self.chunk_size - self.over_lap < end else end
            all_chunks.append(chunk)
            cnt += 1

        return all_chunks


    def _find_boundary(self, end: int , content: str) -> int:
        end_punctuation = ["\n\n", "\n", "。", "！", "？", "!", "?"]
        for end_pt in end_punctuation:
            idx = content.rfind(end_pt, end-100, end)
            if idx != -1:
                return idx + len(end_pt)
        return end

        


