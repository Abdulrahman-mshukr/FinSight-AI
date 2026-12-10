from __future__ import annotations

import hashlib
import json
import pytest
from pathlib import Path


@pytest.fixture
def temp_root(tmp_path: Path) -> Path:
    return tmp_path / "llmops"


@pytest.fixture
def sha256_text():
    return lambda text: hashlib.sha256(text.encode("utf-8")).hexdigest()


@pytest.fixture
def prompt_root(tmp_path: Path) -> Path:
    root = tmp_path / "prompts"
    root.mkdir()
    return root
