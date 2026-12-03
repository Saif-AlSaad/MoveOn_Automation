"""JSON test data loader for decoupled, data-driven test suites."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from config.settings import settings


@lru_cache(maxsize=16)
def load_json_data(filename: str) -> dict[str, Any]:
    """Load and cache a JSON file from the test_data directory."""
    filepath = settings.test_data_dir / filename
    if not filepath.exists():
        raise FileNotFoundError(f"Test data file not found: {filepath}")
    with filepath.open("r", encoding="utf-8") as handle:
        return json.load(handle)
