# NBA Stats MCP Assistant

A Python command-line NBA analytics assistant that gives Google Gemini access to NBA statistics through the Model Context Protocol (MCP). Ask basketball questions in natural language, retrieve real game data, and generate statistical analysis rather than relying on the model's knowledge alone.

## Features

- **League leaders:** Rank players by a selected statistic for a season, including per-game averages or totals.
- **Game leaders:** Look up a specific NBA game by team and date and rank players on both teams.
- **Player trend analysis:** Analyze recent game logs, calculate averages, maximums, minimums, population standard deviation, and compare equally sized game windows when enough data is available.
- **MCP resources:** Attach an NBA team directory or statistics glossary to a question.
- **MCP prompts:** Generate a reusable scouting report that instructs Gemini to use the player trend analysis tool for scoring, rebounding, and assists.
- **Execution tracing:** See which MCP tool, resource, or prompt was used in the terminal.

## Architecture

```text
                        Google Gemini API
                        (interprets and answers)
                               ^
                               |
User <----------------> Gemini chat application
                               |
                          MCP client
                               |
                          MCP server
                     /         |          \
                   Tools    Resources    Prompts
                     |         |          |
                  nba_api   Reference   Scouting
                  + pandas     data      template
```

Gemini selects tools and supplies their arguments; the MCP client executes the calls, and the server retrieves and processes NBA data. Results are returned to Gemini for its final response. Resources and prompts are explicitly requested by the application and supplied as model context. Synchronous NBA API operations run on worker threads to avoid blocking the asynchronous MCP event loop.

The default transport uses a local in-memory MCP session. An optional stdio subprocess mode is also available.

## Getting started

Requirements: Python 3.10-3.13, [uv](https://docs.astral.sh/uv/), and a Gemini API key from [Google AI Studio](https://aistudio.google.com/).

1. Install dependencies:

   ```sh
   uv sync
   ```

2. Copy `.env.example` to `.env` and set your own Gemini API key and a model available to your account. Never commit your API key.

3. Run the assistant:

   ```sh
   uv run python gemini_main.py
   ```

Enter a question, or type `exit` to quit. To try the optional subprocess transport, run `uv run python gemini_main.py --stdio`.

## Examples

### Natural-language tool calls

```text
Who were the top five scorers by points per game in the 2025-26 regular season?
Who led the Celtics game on June 17, 2024 in points?
Analyze Stephen Curry's scoring consistency over his last 10 games of the 2024-25 regular season.
```

### Resource references

```text
@nba://teams Which NBA teams are located in California?
@nba://stats/glossary Explain the difference between STL and TOV.
```

### Reusable scouting prompt

```text
/scout "Stephen Curry" 2024-25 5 "Regular Season"
```

## MCP capabilities

| Tool | Parameters |
| --- | --- |
| `get_league_leaders` | stat, season, limit, per_mode, season_type |
| `get_game_leaders` | team, game_date, stat, limit |
| `get_player_trend_analysis` | player_name, season, stat, limit, season_type |

The common statistical abbreviations are PTS, REB, AST, BLK, STL, and TOV. Seasons use YYYY-YY, game dates use YYYY-MM-DD, and team abbreviations use NBA tricodes such as BOS, LAL, or GSW.

| Resource URI | Contents |
| --- | --- |
| `nba://teams` | Directory of 30 NBA teams, including abbreviations and IDs |
| `nba://stats/glossary` | Definitions of supported statistics |

| Prompt | Parameters |
| --- | --- |
| `player_scouting_report` | player_name, season, limit, season_type |

## Limitations

- NBA data availability depends on the external stats service.
- Specify the season explicitly for time-sensitive questions.
- Statistical trends are descriptive, not predictions, and comparisons require enough recorded games.
- Gemini can make incorrect tool selections or interpretations; execution traces make its tool use visible.

This project is adapted from a sample MCP chat environment. The original Anthropic client files are retained as reference; the NBA assistant uses `gemini_main.py`.
