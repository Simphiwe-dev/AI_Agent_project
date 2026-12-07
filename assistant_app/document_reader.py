"""Extract readable text from supported chat attachments."""

from pathlib import Path
from zipfile import BadZipFile

from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from pypdf import PdfReader
from pypdf.errors import PdfReadError


class DocumentExtractionError(ValueError):
    """Raised when an uploaded document cannot be converted to text."""


def extract_document_text(path: Path) -> str:
    """Extract text from a UTF-8 text file, PDF, or DOCX document."""

    extension = path.suffix.lower()
    try:
        if extension == ".txt":
            text = path.read_text(encoding="utf-8-sig")
        elif extension == ".pdf":
            reader = PdfReader(path)
            text = "\n\n".join(page.extract_text() or "" for page in reader.pages)
        elif extension == ".docx":
            document = Document(path)
            paragraphs = [paragraph.text for paragraph in document.paragraphs]
            tables = [
                "\t".join(cell.text for cell in row.cells)
                for table in document.tables
                for row in table.rows
            ]
            text = "\n".join([*paragraphs, *tables])
        else:
            raise DocumentExtractionError(
                f"Unsupported file type '{extension or '(none)'}'. "
                "Choose a PDF, DOCX, or TXT file."
            )
    except (
        OSError,
        UnicodeError,
        BadZipFile,
        PackageNotFoundError,
        PdfReadError,
        ValueError,
    ) as error:
        if isinstance(error, DocumentExtractionError):
            raise
        raise DocumentExtractionError(
            f"Could not extract text from '{path.name}': {error}"
        ) from error

    if not text.strip():
        raise DocumentExtractionError(
            f"No extractable text was found in '{path.name}'. "
            "Scanned PDFs without a text layer are not supported."
        )
    return text.strip()
