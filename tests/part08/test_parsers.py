from pathlib import Path

import pytest

from finsight.rag.parsers import DocumentParseError, parse_document, parse_text_document


def test_text_parser_returns_one_page(tmp_path: Path):
    path = tmp_path / "report.txt"
    path.write_text("Annual report\nRevenue was 120.", encoding="utf-8")
    pages = parse_text_document(path)
    assert len(pages) == 1
    assert pages[0].page_number == 1
    assert "Revenue" in pages[0].text


def test_form_feed_creates_page_boundaries(tmp_path: Path):
    path = tmp_path / "report.txt"
    path.write_text("Page one\fPage two", encoding="utf-8")
    pages = parse_text_document(path)
    assert [page.page_number for page in pages] == [1, 2]


def test_utf8_bom_is_supported(tmp_path: Path):
    path = tmp_path / "report.txt"
    path.write_text("Revenue", encoding="utf-8-sig")
    assert "Revenue" in parse_document(path)[0].text


def test_unsupported_extension_is_rejected(tmp_path: Path):
    path = tmp_path / "report.docx"
    path.write_bytes(b"x")
    with pytest.raises(Exception, match="Unsupported"):
        parse_document(path)


def test_pdf_parser_rejects_encrypted_or_invalid_content(tmp_path: Path):
    path = tmp_path / "report.pdf"
    path.write_bytes(b"%PDF-1.4\nnot-a-valid-pdf")
    with pytest.raises(DocumentParseError):
        parse_document(path)
