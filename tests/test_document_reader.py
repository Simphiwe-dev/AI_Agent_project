"""Tests for extracting text from supported chat attachments."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from docx import Document

from assistant_app.document_reader import (
    DocumentExtractionError,
    extract_document_text,
)


class DocumentReaderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def test_extracts_utf8_text_and_removes_a_bom(self) -> None:
        path = self.root / "notes.txt"
        path.write_text("\ufeff  Notes from the meeting.  ", encoding="utf-8")

        self.assertEqual(
            extract_document_text(path),
            "Notes from the meeting.",
        )

    def test_extracts_pdf_text_from_each_page(self) -> None:
        path = self.root / "report.pdf"
        path.write_bytes(b"mock PDF")
        first_page = Mock()
        first_page.extract_text.return_value = "First page"
        second_page = Mock()
        second_page.extract_text.return_value = "Second page"

        with patch("assistant_app.document_reader.PdfReader") as pdf_reader:
            pdf_reader.return_value.pages = [first_page, second_page]

            text = extract_document_text(path)

        self.assertEqual(text, "First page\n\nSecond page")
        pdf_reader.assert_called_once_with(path)

    def test_extracts_docx_paragraphs_and_table_cells(self) -> None:
        path = self.root / "notes.docx"
        document = Document()
        document.add_paragraph("Project notes")
        table = document.add_table(rows=1, cols=2)
        table.cell(0, 0).text = "Owner"
        table.cell(0, 1).text = "Alex"
        document.save(path)

        text = extract_document_text(path)

        self.assertIn("Project notes", text)
        self.assertIn("Owner\tAlex", text)

    def test_rejects_unsupported_and_textless_documents(self) -> None:
        unsupported = self.root / "notes.rtf"
        unsupported.write_text("not supported", encoding="utf-8")

        with self.assertRaisesRegex(DocumentExtractionError, "Unsupported file type"):
            extract_document_text(unsupported)

        scanned_pdf = self.root / "scanned.pdf"
        scanned_pdf.write_bytes(b"mock PDF")
        with patch("assistant_app.document_reader.PdfReader") as pdf_reader:
            pdf_reader.return_value.pages = [Mock(extract_text=Mock(return_value=None))]

            with self.assertRaisesRegex(DocumentExtractionError, "No extractable text"):
                extract_document_text(scanned_pdf)

    def test_reports_invalid_text_encoding(self) -> None:
        path = self.root / "invalid.txt"
        path.write_bytes(b"\xff")

        with self.assertRaisesRegex(DocumentExtractionError, "Could not extract text"):
            extract_document_text(path)


if __name__ == "__main__":
    unittest.main()
