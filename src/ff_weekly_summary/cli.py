"""CLI for inspecting prompts, generating recaps, and delivering them to GroupMe."""

import argparse

from ff_weekly_summary.config import load_settings
from ff_weekly_summary.espn import ESPNClient
from ff_weekly_summary.groupme import GroupMeClient
from ff_weekly_summary.llm import LLMClient
from ff_weekly_summary.prompt import build_prompt


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch ESPN league data, build a prompt, and optionally generate and send a recap.",
        epilog=(
            "By default, ESPN's latest fully completed matchup period is used."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--week", 
        type=int, 
        metavar="WEEK", 
        help="Override ESPN's latest fully completed matchup period",
    )
    parser.add_argument(
        "--mode",
        choices=("prompt", "llm", "full"),
        default="prompt",
        help=(
            "prompt prints the generated prompt only; llm prints the LLM recap without "
            "sending; full generates the recap and sends it to GroupMe (default: prompt)"
        ),
    )
    args = parser.parse_args()
    return args


def main() -> None:
    """Fetch league data, then inspect the prompt or generate and deliver a recap."""
    args = _parse_args()
    try:
        settings = load_settings()
    except ValueError as error:
        raise SystemExit(str(error)) from error
    client = ESPNClient(
        settings.espn_league_id,
        settings.espn_season,
        settings.espn_swid,
        settings.espn_s2,
    )
    league_data = client.fetch_week(
        week=args.week,
    )
    prompt = build_prompt(league_data)
    if args.mode == "prompt":
        print("=== Generated prompt ===")
        print(prompt)
        return

    try:
        llm_client = LLMClient(settings.llm_api_key, settings.llm_model)
        recap = llm_client.summarize(prompt)
    except ValueError as error:
        raise SystemExit(str(error)) from error

    print("=== LLM recap ===")
    print(recap)

    if args.mode == "full":
        try:
            groupme_client = GroupMeClient(settings.groupme_bot_id)
            groupme_client.send_message(recap)
        except ValueError as error:
            raise SystemExit(str(error)) from error
        print("\nRecap sent to GroupMe.")


if __name__ == "__main__":
    main()
