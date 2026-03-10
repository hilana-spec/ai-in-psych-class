from __future__ import annotations

from io import BytesIO
from pathlib import Path

from pypdf import PdfReader


class ArticleIngestError(ValueError):
    """Raised when uploaded article content cannot be processed."""


def extract_article_text(filename: str, content: bytes) -> str:
    extension = Path(filename).suffix.lower()
    if extension == ".pdf":
        return _extract_pdf_text(content)
    if extension in {".txt", ".md"}:
        return content.decode("utf-8", errors="ignore").strip()
    raise ArticleIngestError("Unsupported file type. Upload a PDF or plain text file.")


def _extract_pdf_text(content: bytes) -> str:
    try:
        reader = PdfReader(BytesIO(content))
    except Exception as exc:
        raise ArticleIngestError("The PDF could not be read.") from exc
    pages = [page.extract_text() or "" for page in reader.pages]
    text = "\n\n".join(part.strip() for part in pages if part.strip())
    if not text:
        raise ArticleIngestError("No readable text was found in that PDF.")
    return text
