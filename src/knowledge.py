from __future__ import annotations

from pathlib import Path

import yaml

from src.config import ROOT


def _load_yaml(path: Path) -> dict:
    with path.open("r") as f:
        return yaml.safe_load(f) or {}


def load_closet() -> dict:
    return _load_yaml(ROOT / "config" / "closet.yaml")


def load_schedule() -> dict:
    return _load_yaml(ROOT / "config" / "schedule.yaml")


def render_knowledge_block() -> str:
    closet = load_closet()
    schedule = load_schedule()
    return (
        "WARDROBE (YAML):\n"
        f"{yaml.safe_dump(closet, sort_keys=False).strip()}\n\n"
        "DEFAULT WEEKLY SCHEDULE (YAML, calendar events override these when in conflict):\n"
        f"{yaml.safe_dump(schedule, sort_keys=False).strip()}"
    )
