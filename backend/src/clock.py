"""Shared time formatting."""

from datetime import datetime


def timestamp() -> str:
    """Return the current local timestamp in the persisted database format."""
    return datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %:z")
