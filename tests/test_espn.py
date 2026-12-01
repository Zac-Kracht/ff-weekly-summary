from ff_weekly_summary.espn import ESPNClient


def test_espn_client_selects_latest_completed_period_and_normalizes_data(monkeypatch) -> None:
    client = ESPNClient("example-league", 2025)
    league_data = {
        "seasonId": 2025,
        "settings": {
            "name": "Example League",
            "scheduleSettings": {
                "matchupPeriodCount": 1,
                "playoffTeamCount": 2,
                "playoffMatchupPeriodLength": 1,
                "playoffMatchupPeriodLengthByRound": {},
            },
        },
    }
    scores_data = {
        "schedule": [
            {
                "matchupPeriodId": 1,
                "home": {"teamId": 1, "totalPoints": 18.0},
                "away": {"teamId": 2, "totalPoints": 12.0},
                "winner": "HOME",
                "playoffTierType": "NONE",
            },
            {
                "matchupPeriodId": 2,
                "home": {"teamId": 1, "totalPoints": 24.0},
                "away": {"teamId": 2, "totalPoints": 16.0},
                "winner": "HOME",
                "playoffTierType": "WINNERS_BRACKET",
            },
            {
                "matchupPeriodId": 3,
                "home": {"teamId": 1, "totalPoints": 0.0},
                "away": {"teamId": 2, "totalPoints": 0.0},
                "winner": "UNDECIDED",
                "playoffTierType": "WINNERS_BRACKET",
            },
        ]
    }
    teams_data = {
        "members": [
            {"id": "owner-1", "firstName": "Example", "lastName": "One"},
            {"id": "owner-2", "firstName": "Example", "lastName": "Two"},
        ],
        "teams": [
            {
                "id": 1,
                "primaryOwner": "owner-1",
                "abbrev": "ONE",
                "name": "Example One",
                "playoffSeed": 1,
                "record": {"overall": {"wins": 1, "ties": 0, "losses": 0}},
            },
            {
                "id": 2,
                "primaryOwner": "owner-2",
                "abbrev": "TWO",
                "name": "Example Two",
                "playoffSeed": 2,
                "record": {"overall": {"wins": 0, "ties": 0, "losses": 1}},
            },
        ],
    }
    standings_data = {
        "teams": [
            {"id": 1, "playoffClinchType": "UNKNOWN"},
            {"id": 2, "playoffClinchType": "ELIMINATED"},
        ]
    }
    rosters_data = {
        "teams": [
            {
                "id": 1,
                "roster": {
                    "entries": [
                        {
                            "lineupSlotId": 0,
                            "playerPoolEntry": {
                                "player": {"fullName": "Example Player", "proTeamId": 1},
                                "appliedStatTotal": 24.0,
                            },
                        }
                    ]
                },
            }
        ]
    }
    responses = {
        None: league_data,
        "mMatchupScore": scores_data,
        "mTeam": teams_data,
        "mStandings": standings_data,
        "mRoster": rosters_data,
    }
    monkeypatch.setattr(client, "_get", lambda view=None: responses[view])

    data = client.fetch_week()

    assert data["week"] == 2
    assert data["isPlayoffs"] is True
    assert data["playoffRound"] == 1
    assert data["isChampionship"] is True
    assert data["teams"][1]["eliminatedFromPlayoffs"] is True
    assert "roster" not in data["teams"][0]
    assert (
        data["matchups"][0]["results"][0]["roster"][0]["playerName"]
        == "Example Player"
    )
    assert data["weeklyHighScorers"][0]["ownerName"] == "Example One"
    assert data["weeklyLowScorers"][0]["ownerName"] == "Example Two"
