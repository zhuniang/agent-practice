"""
离线流水线 Step 1：文档解析与预处理
支持 PDF / Word / HTML / Markdown / TXT
"""
import re
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Document:
    """解析后的文档对象"""
    content: str
    source: str
    metadata: dict = field(default_factory=dict)


class DocumentParser:
    """多格式文档解析器"""

    def parse(self, file_path: str) -> Document:
        path = Path(file_path)
        suffix = path.suffix.lower()

        parsers = {
            ".pdf":  self._parse_pdf,
            ".docx": self._parse_docx,
            ".doc":  self._parse_docx,
            ".html": self._parse_html,
            ".htm":  self._parse_html,
            ".md":   self._parse_markdown,
            ".txt":  self._parse_text,
        }
        parser_fn = parsers.get(suffix, self._parse_text)
        content, metadata = parser_fn(path)

        return Document(content=content, source=str(path), metadata=metadata)


    # ──────────────────────── 各格式解析 ────────────────────────

    def _parse_pdf(self, path: Path) -> tuple[str, dict]:
        from pypdf import PdfReader
        reader = PdfReader(str(path))
        pages = []
        for i, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            pages.append(text)
        return "\n".join(pages), {"pages": len(reader.pages)}

    def _parse_markdown(self, path: Path) -> tuple[str, dict]:
        import markdown
        from bs4 import BeautifulSoup
        md_text = path.read_text(encoding="utf-8", errors="ignore")
        html = markdown.markdown(md_text)
        soup = BeautifulSoup(html, "lxml")
        return soup.get_text(separator="\n"), {"format": "markdown"}
    def _parse_docx(self, path: Path) -> tuple[str, dict]:
        pass
    def _parse_html(self, path: Path) -> tuple[str, dict]:
        pass
    def _parse_text(self, path: Path) -> tuple[str, dict]:
        pass

    # ──────────────────────── 文本清洗 ────────────────────────

    def _clean(self, text: str) -> str:
        """去噪：合并多余空白行、去除不可见字符"""
        text = re.sub(r"\r\n", "\n", text)
        text = re.sub(r"[^\S\n]", "", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()