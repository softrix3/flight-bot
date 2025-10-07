"""Generic utilities used across the codebase."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any]:
    """Load JSON data from *path* and return a dictionary."""

    with path.open("r", encoding="utf-8") as handler:
        return json.load(handler)
