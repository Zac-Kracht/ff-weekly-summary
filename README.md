# Fantasy Football Weekly Summary

A reusable Python project for collecting ESPN Fantasy Football league data, generating a recap with an LLM, and optionally posting it to GroupMe. Fork or clone the repository, configure your own league credentials, and customize the starter prompt for your league.

## Project layout

```text
.
├── prompts/weekly_summary.md       # Editable starter recap instructions
├── src/ff_weekly_summary/
│   ├── config.py                   # Environment-backed settings
│   ├── espn.py                     # ESPN API client and normalized data
│   ├── prompt.py                   # Prompt template + league JSON
│   ├── llm.py                      # OpenAI LLM adapter
│   ├── groupme.py                  # GroupMe bot adapter
│   └── cli.py                      # Prompt, LLM, and GroupMe modes
├── tests/
│   ├── test_cli.py                  # CLI argument parsing
│   ├── test_espn.py                 # ESPN data normalization
│   ├── test_groupme.py              # Message chunk boundaries
│   └── test_prompt.py               # Prompt template and data injection
├── pyproject.toml
└── .env.example
```

## Setup

Requires Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
cp .env.example .env
```

Edit `.env` and set `ESPN_LEAGUE_ID` to your ESPN league ID and `ESPN_SEASON` to the season year. These values are required; the project does not default to a particular league or season. The league must be publicly viewable for the CLI to access it without ESPN cookies. For private ESPN leagues, set `ESPN_SWID` and `ESPN_S2` using your own ESPN cookies. Set `LLM_API_KEY` to use LLM modes and `GROUPME_BOT_ID` to use GroupMe delivery. Keep `.env` private and out of version control. Treat ESPN cookies, the LLM API key, and the GroupMe bot ID as credentials; do not commit or share them. Anyone with your bot ID may be able to post to the GroupMe group assigned to that bot.

LLM modes send the prompt and its included league data to OpenAI to generate the recap. This data can include owner and team names, scores, standings, and player rosters. Review the data and your provider's terms before using an LLM with a league.

## Run unit tests

Install the development dependencies with `python -m pip install -e ".[dev]"`, then run:

```bash
python -m pytest
```

The small unit suite covers CLI arguments, mocked ESPN data normalization, prompt data injection, and GroupMe message chunking. It uses local inputs only and does not call ESPN, OpenAI, or GroupMe.

## Inspect a week's ESPN data

By default, the CLI uses the latest matchup period where every actual matchup has a completed result. It derives whether that period is in the playoffs, the playoff round, and whether it is the championship from league settings.

Use `--week` to override the automatically selected period. Choose an execution mode with `--mode`:

```bash
ff-weekly-summary                           # print prompt only (default)
ff-weekly-summary --week 10 --mode llm      # call LLM and print recap; no GroupMe send
ff-weekly-summary --mode full               # call LLM, print recap, and send to GroupMe
```

The default mode is `prompt`, which does not call the LLM or send to GroupMe. Use `--mode llm` to generate and print a recap without sending. Use `--mode full` only when you intend to post to the GroupMe group associated with `GROUPME_BOT_ID`. In `full` mode, the recap is split into messages of at most 1,000 characters at word boundaries.

## Customize the prompt

Edit `prompts/weekly_summary.md` to change the recap's tone, format, priorities, or league-specific rules. The starter prompt is not tied to a particular league. ESPN-provided data is appended to the prompt automatically; details such as custom prizes, penalties, and traditions should be added to the prompt if you want the recap to mention them.

## Connect the GroupMe bot

1. Open [GroupMe's bot page](https://dev.groupme.com/bots) and sign in.
2. Create a bot, choose your league's group, give it a name, and save it. GroupMe will provide a bot ID; the bot is assigned to the selected group. See the [official bot tutorial](https://dev.groupme.com/tutorials/bots).
3. Put that bot ID in the project root `.env` file:

   ```dotenv
   GROUPME_BOT_ID=your-bot-id
   ```

When ready to send a recap, use `--mode full`; ESPN selects the latest fully completed matchup period unless you pass `--week`.

The same collector and prompt builder can be called from Python:

```python
from ff_weekly_summary.config import load_settings
from ff_weekly_summary.espn import ESPNClient
from ff_weekly_summary.prompt import build_prompt

settings = load_settings()
league_data = ESPNClient(
    settings.espn_league_id,
    settings.espn_season,
    settings.espn_swid,
    settings.espn_s2,
).fetch_week(week=10)  # omit week to use ESPN's latest fully completed matchup period
prompt = build_prompt(league_data)
```

ESPN's fantasy endpoints can change, and private leagues may require authentication cookies.
