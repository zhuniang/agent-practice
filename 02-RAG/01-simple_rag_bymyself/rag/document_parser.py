"""文本提取器
"""
from dataclasses import dataclass, field
from pathlib import Path
@dataclass
class Document:
    content: str
    source: str
    metadata: dict = field(default_factory=dict)


class DocumentParser:
    def __init__(self):
        self.PARSER_DICT = {
            ".md": self._markdown_parse,
            ".pdf": self._pdf_parse,
            ".txt": self._text_parse,
        }

    def parse(self, doc_path: str) -> Document:


        path = Path(doc_path)
        suffix = path.suffix.lower()
        
        parser_fn = self.PARSER_DICT.get(suffix, self._text_parse)
        content, metadata = parser_fn(doc_path)
        content = self._clean(content)
        return Document(content=content, source=doc_path, metadata=metadata)

    def _markdown_parse(self, doc_path: str) -> tuple[str, dict]:
        import markdown
        from bs4 import BeautifulSoup
        path = Path(doc_path)
        md_text = path.read_text(encoding="utf-8", errors="ignore")
        html = markdown.markdown(md_text)
        soup = BeautifulSoup(html, "lxml")
        return soup.get_text(separator="\n"), {"format": "markdown"}

    def _pdf_parse(self, doc_path: str) -> tuple[str, dict]:
        pass
    def _text_parse(self, doc_path: str) -> tuple[str, dict]:
        pass
    def _clean(self, text: str) -> str:
        import re
        text = re.sub(r"\r\n", "\n", text)
        text = re.sub(r"[^\S\n]", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()



