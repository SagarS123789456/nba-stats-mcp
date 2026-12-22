# NBA Stats MCP Assistant

A Python command-line NBA analytics assistant that uses Google Gemini and the Model Context Protocol (MCP) to answer basketball statistics questions using data from `nba_api`.

## Features

- Ask natural-language questions about NBA league leaders.
- Rank players by points, rebounds, assists, blocks, steals, and other available statistics.
- Select a season, regular season or playoffs, per-game averages or totals, and a result limit.
- Discover and call MCP tools automatically when a question requires statistics.
- Answer general basketball questions without calling a stats tool.

## Architecture

```text
User -> Gemini chat -> MCP client -> MCP server -> NBA API
          ^                 |           |
          +----- tool results ----------+
```

The server exposes `get_league_leaders`. Gemini chooses the tool and its arguments, the MCP client sends the request, and the server fetches and ranks player data. Gemini then uses the returned data to formulate its answer. The default transport uses a local in-memory MCP session; a separate stdio server is also available.

## Getting started

Requirements: Python 3.10–3.13, [uv](https://docs.astral.sh/uv/), and a Gemini API key from [Google AI Studio](https://aistudio.google.com/).

1. Install dependencies with `uv sync`.
2. Copy `.env.example` to `.env` and set your own Gemini API key and a model available to your account.
3. Run the assistant:

```sh
uv run python gemini_main.py
```

Enter a question, or type `exit` to quit. To try the optional subprocess transport, run `uv run python gemini_main.py --stdio`.

## Examples

```text
Who were the top five scorers by points per game in the 2025-26 regular season?
Who led the league in total blocks during the 2024-25 playoffs?
What is a triple-double?
```

## Current MCP tool

`get_league_leaders(stat, season, limit, per_mode, season_type)`

| Parameter | Example |
| --- | --- |
| `stat` | `PTS` |
| `season` | `2025-26` |
| `limit` | `5` |
| `per_mode` | `PerGame` |
| `season_type` | `Regular Season` |

## Project status

The league leaders tool is implemented. Game-level statistics and additional player and team analytics are planned. NBA data availability depends on the external stats service; API errors and timeouts are handled rather than inventing statistics.

This project is adapted from a sample MCP chat environment. The original Anthropic client files are retained as reference; the NBA assistant uses `gemini_main.py`.
