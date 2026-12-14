import io
from pathlib import Path

from pypdf import PdfReader

from .chunking import chunk_text


class ExtractError(Exception):
    """The file could not be turned into text. The message is safe to show to users."""


def extract_pages(filename: str, data: bytes) -> list[str]:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        try:
            reader = PdfReader(io.BytesIO(data))
            if reader.is_encrypted and not reader.decrypt(""):
                raise ExtractError("This PDF is password protected.")
            pages = [(p.extract_text() or "") for p in reader.pages]
        except ExtractError:
            raise
        except Exception as e:
            raise ExtractError(f"Could not read this PDF ({type(e).__name__}).") from e
    elif ext in (".txt", ".md"):
        text = data.decode("utf-8", errors="replace")
        pages = chunk_text(text, size=3000, overlap=0)  # treat ~3000-char sections as "pages"
    else:
        raise ExtractError("Unsupported file type. Upload a PDF, TXT or MD file.")

    if not any(p.strip() for p in pages):
        raise ExtractError("No text found. Scanned PDFs need OCR, which Pagewise does not do yet.")
    return pages
