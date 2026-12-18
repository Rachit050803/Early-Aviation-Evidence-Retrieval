"""Load project settings from config.yaml and resolve paths against the project root."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

ROOT: Path = Path(__file__).resolve().parent.parent


def load_config(path: Path | None = None) -> dict[str, Any]:
    """Return the parsed config.yaml (defaults to the one in the project root)."""
    with open(path or ROOT / "config.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def project_path(rel: str) -> Path:
    """Turn a root-relative path from the config into an absolute Path."""
    return ROOT / rel
