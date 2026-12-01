"""Application configuration loaded from environment variables."""

from dataclasses import dataclass
import os

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    espn_league_id: str
    espn_season: int
    espn_swid: str | None = None
    espn_s2: str | None = None
    llm_api_key: str | None = None
    llm_model: str = "gpt-4o-mini"
    groupme_bot_id: str | None = None


def load_settings() -> Settings:
    """Read settings from the environment (and a local .env file, if present)."""
    load_dotenv()
    league_id = os.getenv("ESPN_LEAGUE_ID", "").strip()
    season_value = os.getenv("ESPN_SEASON", "").strip()
    if not league_id or not season_value:
        raise ValueError("Set ESPN_LEAGUE_ID and ESPN_SEASON in your .env file.")
    if len(season_value) != 4 or not season_value.isdecimal():
        raise ValueError("ESPN_SEASON must be a four-digit year.")

    return Settings(
        espn_league_id=league_id,
        espn_season=int(season_value),
        espn_swid=os.getenv("ESPN_SWID"),
        espn_s2=os.getenv("ESPN_S2"),
        llm_api_key=os.getenv("LLM_API_KEY"),
        llm_model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
        groupme_bot_id=os.getenv("GROUPME_BOT_ID"),
    )
