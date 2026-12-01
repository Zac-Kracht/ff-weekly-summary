"""Fetch and normalize league data from ESPN Fantasy Football."""

from typing import Any

import requests

POSITIONS = {
    0: "Quarterback", 2: "Running Back", 4: "Wide Receiver", 6: "Tight End",
    16: "Defense/Special Teams", 17: "Kicker", 23: "Flex",
}
NFL_TEAMS = {
    1: "Atlanta Falcons", 2: "Buffalo Bills", 3: "Chicago Bears", 4: "Cincinnati Bengals",
    5: "Cleveland Browns", 6: "Dallas Cowboys", 7: "Denver Broncos", 8: "Detroit Lions",
    9: "Green Bay Packers", 10: "Tennessee Titans", 11: "Indianapolis Colts",
    12: "Kansas City Chiefs", 13: "Las Vegas Raiders", 14: "Los Angeles Rams",
    15: "Miami Dolphins", 16: "Minnesota Vikings", 17: "New England Patriots",
    18: "New Orleans Saints", 19: "New York Giants", 20: "New York Jets",
    21: "Philadelphia Eagles", 22: "Arizona Cardinals", 23: "Pittsburgh Steelers",
    24: "Los Angeles Chargers", 25: "San Francisco 49ers", 26: "Seattle Seahawks",
    27: "Tampa Bay Buccaneers", 28: "Washington Commanders", 29: "Carolina Panthers",
    30: "Jacksonville Jaguars", 33: "Baltimore Ravens", 34: "Houston Texans",
}


class ESPNClient:
    """Small ESPN API client. Private league cookies are optional."""

    def __init__(self, league_id: str, season: int, swid: str | None = None,
                 espn_s2: str | None = None, timeout: float = 20) -> None:
        self.base_url = (
            "https://lm-api-reads.fantasy.espn.com/apis/v3/games/ffl/"
            f"seasons/{season}/segments/0/leagues/{league_id}"
        )
        self.timeout = timeout
        self.session = requests.Session()
        if swid:
            self.session.cookies.set("SWID", swid)
        if espn_s2:
            self.session.cookies.set("espn_s2", espn_s2)

    def _get(self, view: str | None = None) -> dict[str, Any]:
        response = self.session.get(
            self.base_url, params={"view": view} if view else None, timeout=self.timeout
        )
        response.raise_for_status()
        return response.json()

    def fetch_week(
        self,
        week: int | None = None,
    ) -> dict[str, Any]:
        """Return normalized data for a requested or latest fully completed matchup period."""
        league_data = self._get()
        settings = league_data.get("settings", {})
        schedule_settings = settings.get("scheduleSettings", {})
        if not schedule_settings:
            settings = self._get("mSettings").get("settings", settings)
            schedule_settings = settings.get("scheduleSettings", {})

        scores_data = self._get("mMatchupScore")
        if week is None:
            results_by_period: dict[int, list[bool]] = {}
            for matchup in scores_data.get("schedule", []):
                period = matchup.get("matchupPeriodId")
                if period is None or not matchup.get("home") or not matchup.get("away"):
                    continue
                completed = matchup.get("winner") in {"HOME", "AWAY", "TIE"}
                results_by_period.setdefault(period, []).append(completed)

            completed_periods = [
                period
                for period, results in results_by_period.items()
                if results and all(results)
            ]
            if not completed_periods:
                raise ValueError(
                    "ESPN has no fully completed matchup period to select; pass --week explicitly."
                )
            week = max(completed_periods)

        regular_season_weeks = schedule_settings.get("matchupPeriodCount")
        playoff_team_count = schedule_settings.get("playoffTeamCount", 0)
        playoff_rounds = (playoff_team_count - 1).bit_length() if playoff_team_count > 1 else 0
        default_round_length = schedule_settings.get("playoffMatchupPeriodLength", 1)
        round_lengths_by_round = schedule_settings.get("playoffMatchupPeriodLengthByRound", {})
        round_lengths = [
            int(round_lengths_by_round.get(str(round_number)) or default_round_length)
            for round_number in range(1, playoff_rounds + 1)
        ]
        playoff_weeks = sum(round_lengths)
        playoff_offset = week - regular_season_weeks if regular_season_weeks is not None else 0
        is_playoffs = 0 < playoff_offset <= playoff_weeks
        playoff_round = 0
        if is_playoffs:
            elapsed_periods = 0
            for round_number, round_length in enumerate(round_lengths, start=1):
                elapsed_periods += round_length
                if playoff_offset <= elapsed_periods:
                    playoff_round = round_number
                    break
        is_championship = is_playoffs and playoff_round == playoff_rounds

        teams_data = self._get("mTeam")
        standings_data = self._get("mStandings")
        rosters_data = self._get("mRoster")

        owners = {
            member["id"]: f'{member["firstName"].capitalize()} {member["lastName"].capitalize()}'
            for member in teams_data.get("members", [])
        }
        playoff_status_by_team_id = {
            team["id"]: team.get("playoffClinchType")
            for team in standings_data.get("teams", [])
        }
        teams: dict[int, dict[str, Any]] = {}
        for team in teams_data.get("teams", []):
            record = team.get("record", {}).get("overall", {})
            teams[team["id"]] = {
                "ownerName": owners.get(team.get("primaryOwner"), "Unknown owner"),
                "abbreviation": team.get("abbrev"), "teamName": team.get("name"),
                "currentRank": team.get("playoffSeed"),
                "eliminatedFromPlayoffs": (
                    playoff_status_by_team_id.get(team["id"]) == "ELIMINATED"
                ),
                "pointsForThisSeason": record.get("pointsFor"),
                "pointsAgainstThisSeason": record.get("pointsAgainst"),
                "currentRecordWins": record.get("wins"), "currentRecordTies": record.get("ties"),
                "currentRecordLosses": record.get("losses"),
            }
        rosters_by_team_id: dict[int, list[dict[str, Any]]] = {
            team_id: [] for team_id in teams
        }
        for team in rosters_data.get("teams", []):
            team_id = team["id"]
            for entry in team.get("roster", {}).get("entries", []):
                slot = entry.get("lineupSlotId")
                player = entry.get("playerPoolEntry", {}).get("player", {})
                if slot in POSITIONS and team_id in teams:
                    rosters_by_team_id[team_id].append({
                        "playerName": player.get("fullName"),
                        "nflTeam": NFL_TEAMS.get(player.get("proTeamId"), "Unknown"),
                        "pointsScored": entry.get("playerPoolEntry", {}).get("appliedStatTotal", 0),
                        "position": POSITIONS[slot],
                    })

        current_week_matchups = [
            matchup
            for matchup in scores_data.get("schedule", [])
            if matchup.get("matchupPeriodId") == week
            and matchup.get("home")
            and matchup.get("away")
        ]
        losers_bracket_candidates = []
        for index, matchup in enumerate(current_week_matchups):
            tier_type = str(matchup.get("playoffTierType", "NONE")).upper()
            if "LOSER" in tier_type or "CONSOLATION" in tier_type or "TOILET" in tier_type:
                home_seed = teams.get(matchup["home"].get("teamId"), {}).get("currentRank")
                away_seed = teams.get(matchup["away"].get("teamId"), {}).get("currentRank")
                if home_seed is not None and away_seed is not None:
                    losers_bracket_candidates.append((home_seed + away_seed, index))
        last_place_matchup_index = (
            max(losers_bracket_candidates)[1] if losers_bracket_candidates else None
        )

        matchups = []
        for index, matchup in enumerate(current_week_matchups):
            results = []
            for side, label in (("home", "HOME"), ("away", "AWAY")):
                data = matchup[side]
                team_id = data.get("teamId")
                team = teams.get(team_id, {})
                winner = matchup.get("winner")
                results.append({
                    "teamName": team.get("teamName", "Unknown team"),
                    "ownerName": team.get("ownerName", "Unknown owner"),
                    "points": data.get("totalPoints", 0),
                    "result": "TIE" if winner == "TIE" else ("WIN" if winner == label else "LOSS"),
                    "roster": rosters_by_team_id.get(team_id, []),
                })
            matchup_data = {"results": results}
            tier_type = str(matchup.get("playoffTierType", "NONE")).upper()
            if tier_type != "NONE":
                if "LOSER" in tier_type or "CONSOLATION" in tier_type or "TOILET" in tier_type:
                    matchup_data["bracket"] = "losers"
                else:
                    matchup_data["bracket"] = "playoff"

                if is_championship:
                    if matchup_data["bracket"] == "playoff":
                        matchup_data["placement"] = "championship"
                    elif tier_type == "TOILET_BOWL" or index == last_place_matchup_index:
                        matchup_data["placement"] = "last_place"
            matchups.append(matchup_data)

        weekly_scores = []
        for matchup in current_week_matchups:
            if matchup.get("winner") not in {"HOME", "AWAY", "TIE"}:
                continue
            for side in ("home", "away"):
                side_data = matchup[side]
                team = teams.get(side_data.get("teamId"), {})
                weekly_scores.append({
                    "teamName": team.get("teamName", "Unknown team"),
                    "ownerName": team.get("ownerName", "Unknown owner"),
                    "points": side_data.get("totalPoints", 0),
                })

        if weekly_scores:
            high_score = max(score["points"] for score in weekly_scores)
            low_score = min(score["points"] for score in weekly_scores)
            weekly_high_scorers = [
                score for score in weekly_scores if score["points"] == high_score
            ]
            weekly_low_scorers = [
                score for score in weekly_scores if score["points"] == low_score
            ]
        else:
            weekly_high_scorers = []
            weekly_low_scorers = []

        return {
            "season": league_data.get("seasonId"),
            "leagueName": settings.get("name"),
            "leagueSettings": {
                "numRegularSeasonWeeks": regular_season_weeks,
                "numPlayoffWeeks": playoff_weeks,
            },
            "week": week,
            "isPlayoffs": is_playoffs, "playoffRound": playoff_round,
            "isChampionship": is_championship,
            "weeklyHighScorers": weekly_high_scorers,
            "weeklyLowScorers": weekly_low_scorers,
            "teams": list(teams.values()), "matchups": matchups,
        }
