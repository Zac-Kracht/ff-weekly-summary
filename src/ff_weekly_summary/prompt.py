"""Prompt loading and league-data injection."""

import json
from pathlib import Path
from typing import Any


PROMPT_PATH = Path(__file__).resolve().parents[2] / "prompts" / "weekly_summary.md"


def build_prompt(league_data: dict[str, Any], template_path: Path = PROMPT_PATH) -> str:
    """Load the reusable prompt and append normalized weekly league data as JSON."""
    template = template_path.read_text(encoding="utf-8")
    payload = json.dumps(league_data, indent=2, ensure_ascii=False)
    return f"{template.rstrip()}\n\n## League data (JSON)\n```json\n{payload}\n```\n"
