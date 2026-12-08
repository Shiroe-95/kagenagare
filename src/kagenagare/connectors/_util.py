"""Shared helpers for connectors."""

from __future__ import annotations


def text(value: object, default: str = "") -> str:
    """Coerce a JSON field to text; ``None``/missing become ``default`` (not "None")."""
    return default if value is None else str(value)
