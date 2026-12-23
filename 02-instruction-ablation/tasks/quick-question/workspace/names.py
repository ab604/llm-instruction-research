import re


def clean_name(raw: str) -> str:
    """Turn a free-text label into a column name."""
    return re.sub(r"[^a-z0-9]+", "_", raw.strip().lower()).strip("_")
