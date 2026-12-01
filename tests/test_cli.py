import sys

from ff_weekly_summary import cli


def test_cli_defaults_to_automatic_week_and_prompt_mode(monkeypatch) -> None:
    monkeypatch.setattr(sys, "argv", ["ff-weekly-summary"])

    args = cli._parse_args()

    assert args.week is None
    assert args.mode == "prompt"


def test_cli_accepts_week_override(monkeypatch) -> None:
    monkeypatch.setattr(
        sys, "argv", ["ff-weekly-summary", "--week", "7", "--mode", "prompt"]
    )

    args = cli._parse_args()

    assert args.week == 7
    assert args.mode == "prompt"
