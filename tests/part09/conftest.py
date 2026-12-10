import pytest


@pytest.fixture
def sample_payload():
    return {"query": "revenue growth", "metadata_filters": {"fiscal_year": 2025}}
