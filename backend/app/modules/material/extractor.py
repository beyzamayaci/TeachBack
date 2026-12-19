"""Material processing: turns an uploaded file into plain text.

Page and slide numbers are kept inside the text as markers (`[[page 4]]`, `[[slide 6]]`) so that
retrieval and the AI can cite where a statement comes from, without any extra table.
"""
import io
import os
import re
from dataclasses import dataclass

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from app.core.exceptions import UnprocessableError

MARKER_PATTERN = re.compile(r"\[\[(page|slide) (\d+)\]\]")
SUPPORTED_EXTENSIONS = {".pdf", ".pptx", ".txt", ".md"}

SCANNED_PDF_MESSAGE = "No selectable text found. This looks like a scan. Try a text-based PDF."


@dataclass(frozen=True)
class ExtractedText:
    text: str


def count_units(text: str) -> int | None:
    """Number of pages or slides, or None when the text has no markers (plain notes)."""
    count = len(MARKER_PATTERN.findall(text))
    return count or None


class TextExtractor:
    def extract(self, filename: str, data: bytes) -> ExtractedText:
        extension = os.path.splitext(filename)[1].lower()
        if extension not in SUPPORTED_EXTENSIONS:
            raise UnprocessableError("Unsupported file type. Upload a PDF, PPTX or TXT file.")
        if not data:
            raise UnprocessableError("The file is empty.")
        if extension == ".pdf":
            text = self._extract_pdf(data)
        elif extension == ".pptx":
            text = self._extract_pptx(data)
        else:
            text = self._decode_text(data)
        text = text.strip()
        if not text:
            raise UnprocessableError(SCANNED_PDF_MESSAGE if extension == ".pdf" else "The file has no readable text.")
        return ExtractedText(text=text)

    @staticmethod
    def _decode_text(data: bytes) -> str:
        for encoding in ("utf-8-sig", "utf-16", "cp1254", "latin-1"):
            try:
                return data.decode(encoding)
            except UnicodeError:
                continue
        return data.decode("utf-8", errors="replace")

    @staticmethod
    def _extract_pdf(data: bytes) -> str:
        try:
            reader = PdfReader(io.BytesIO(data))
            if reader.is_encrypted and not reader.decrypt(""):
                raise UnprocessableError("This PDF is password protected.")
            parts: list[str] = []
            for number, page in enumerate(reader.pages, start=1):
                page_text = (page.extract_text() or "").strip()
                if page_text:
                    parts.append(f"[[page {number}]]\n{page_text}")
            return "\n\n".join(parts)
        except UnprocessableError:
            raise
        except (PyPdfError, ValueError, KeyError, OSError) as exc:
            raise UnprocessableError("Could not read this PDF.") from exc

    @staticmethod
    def _extract_pptx(data: bytes) -> str:
        from pptx import Presentation  # imported here: only needed for slide decks

        try:
            presentation = Presentation(io.BytesIO(data))
        except Exception as exc:  # python-pptx raises several unrelated error types for bad files
            raise UnprocessableError("Could not read this PPTX file.") from exc
        parts: list[str] = []
        for number, slide in enumerate(presentation.slides, start=1):
            lines: list[str] = []
            for shape in slide.shapes:
                if shape.has_text_frame:
                    lines.extend(p.text.strip() for p in shape.text_frame.paragraphs if p.text.strip())
                if getattr(shape, "has_table", False) and shape.has_table:
                    for row in shape.table.rows:
                        cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                        if cells:
                            lines.append(" | ".join(cells))
            if lines:
                parts.append(f"[[slide {number}]]\n" + "\n".join(lines))
        return "\n\n".join(parts)
