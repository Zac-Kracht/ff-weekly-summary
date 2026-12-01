import json

from ff_weekly_summary.prompt import build_prompt


def test_build_prompt_appends_league_data_as_json(tmp_path) -> None:
    template_path = tmp_path / "prompt.md"
    template_path.write_text("Summarize this league.", encoding="utf-8")
    league_data = {"leagueName": "Example League", "week": 4}

    prompt = build_prompt(league_data, template_path)

    assert prompt.startswith("Summarize this league.\n\n## League data (JSON)")
    assert json.dumps(league_data, indent=2, ensure_ascii=False) in prompt
