from finsight.rag.table_extraction import make_financial_table, normalize_table_rows, table_to_text


def test_normalize_table_rows_trims_cells():
    rows = normalize_table_rows([[" Year ", " Revenue "], [2025, " 120 "]])
    assert rows == (("Year", "Revenue"), ("2025", "120"))


def test_empty_table_returns_none():
    assert make_financial_table("t1", 1, [["", ""]]) is None


def test_table_text_preserves_headers_and_rows():
    table = make_financial_table("t1", 4, [["Year", "Revenue"], ["2025", "120"]], title="Revenue", currency="USD", unit="millions")
    rendered = table_to_text(table)
    assert "TABLE: Revenue" in rendered
    assert "Year | Revenue" in rendered
    assert "2025 | 120" in rendered
    assert "CURRENCY: USD" in rendered


def test_table_page_must_be_positive():
    import pytest
    with pytest.raises(ValueError, match="page_number"):
        make_financial_table("t1", 0, [["A"], ["B"]])
