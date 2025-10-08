"""Static geo datasets used for local autocomplete fallback."""

from pathlib import Path

DATA_ROOT = Path(__file__).resolve().parent

__all__ = ["DATA_ROOT"]
