from os import stat

from mcp.server.fastmcp import FastMCP
from nba_api.stats.endpoints import LeagueDashPlayerStats
from nba_api.stats.static import teams
from nba_api.stats.endpoints import LeagueGameFinder
from nba_api.stats.endpoints import BoxScoreTraditionalV3
from nba_api.stats.endpoints import PlayerGameLog
from nba_api.stats.static import players
import pandas as pd
from nba_api.stats.static import players
import json
import asyncio

mcp = FastMCP("NBAStats", log_level="ERROR")


docs = {
    "deposition.md": "This deposition covers the testimony of Angela Smith, P.E.",
    "report.pdf": "The report details the state of a 20m condenser tower.",
    "financials.docx": "These financials outline the project's budget and expenditures.",
    "outlook.pdf": "This document presents the projected future performance of the system.",
    "plan.md": "The plan outlines the steps for the project's implementation.",
    "spec.txt": "These specifications define the technical requirements for the equipment.",
}



# TODO: Write a tool to return league leaders


def get_league_leaders(
    stat: str,
    season: str,
    limit: int,
    per_mode: str,
    season_type: str
):
    """
    Retrieve NBA league leaders ranked by a requested statistic.
    stat: PTS, REB, AST, BLK, STL, or TOV.
    season: NBA season, formatted as YYYY-YY.
    limit: Number of players to return.
    per_mode: PerGame or Totals.
    season_type: Regular Season or Playoffs.
    """
    stat = stat.strip().upper()
    if not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100.")
    try:
        stats = LeagueDashPlayerStats(
            season=season,
            per_mode_detailed=per_mode,
            season_type_all_star=season_type,
            timeout=15,
        )
    except Exception as exc:
        raise RuntimeError("The NBA stats request failed or timed out. Please try again later.") from exc
    df = stats.get_data_frames()[0]
    if stat not in df.columns:
        raise ValueError(f"Unknown NBA statistical column: {stat}")
    sorted_df = df.sort_values(by=stat, ascending=False)
    leaders = sorted_df.head(limit)
    return leaders.to_dict(orient="records")


@mcp.tool(name="get_league_leaders", description=get_league_leaders.__doc__)
async def get_league_leaders_mcp(
    stat: str,
    season: str,
    limit: int,
    per_mode: str,
    season_type: str,
):
    # Network I/O cannot block the MCP server's asynchronous event loop.
    # Keep the original data function available for independent testing.
    return await asyncio.to_thread(
        get_league_leaders, stat, season, limit, per_mode, season_type
    )
    


# TODO: Write a tool to get game leaders

def get_game_leaders(
    team: str,
    game_date: str,
    stat: str,
    limit: int
):
    """
    Retrieve statistical leaders from a specific NBA game.
    team: NBA team abbreviation, e.g. BOS or LAL.
    game_date: Date in YYYY-MM-DD format.
    stat: PTS, REB, AST, BLK, STL, or TOV.
    limit: Number of players to return.
    """
    team_info = teams.find_team_by_abbreviation(team)
    if not team_info:
        raise ValueError(f"Unknown NBA team abbreviation: {team}")
    team_id = team_info["id"]
    games = LeagueGameFinder(
        team_id_nullable=team_id,
        date_from_nullable=game_date,
        date_to_nullable=game_date,
        timeout=15
    )
    df = games.get_data_frames()[0]
    if df.empty:
        raise ValueError(f"No games found for {team} on {game_date}.")
    game_id = df.iloc[0]["GAME_ID"]
    box_score = BoxScoreTraditionalV3(game_id=game_id, timeout=15)
    players_df = box_score.player_stats.get_data_frame()
    stat_mapping = {
    "PTS": "points",
    "REB": "reboundsTotal",
    "AST": "assists",
    "BLK": "blocks",
    "STL": "steals",
    "TOV": "turnovers"
    }
    stat = stat.strip().upper()
    if stat not in stat_mapping:
        raise ValueError(f"Unknown statistical abbreviation: {stat}")
    stat_column = stat_mapping[stat]
    players_df = players_df.sort_values(by = stat_column, ascending = False)
    leaders = players_df.head(limit)
    return leaders.to_dict(orient="records")

@mcp.tool(name="get_game_leaders", description=get_game_leaders.__doc__)
async def get_game_leaders_mcp(
    team: str,
    game_date: str,
    stat: str,
    limit: int
):
    return await asyncio.to_thread(
        get_game_leaders, team, game_date, stat, limit
    )
    
        
# TODO: Write a tool to get a player's trend analysis


def get_player_trend_analysis(
    player_name: str,
    season: str,
    stat: str,
    limit: int,
    season_type: str
):
    """
    Analyze a player's recent statistical performance
    and compare it with their previous games.

    player_name: Full NBA player name.
    season: NBA season formatted as YYYY-YY.
    stat: PTS, REB, AST, BLK, STL, or TOV.
    limit: Number of recent games to analyze.
    season_type: Regular Season or Playoffs.
    """

    stat = stat.strip().upper()

    if stat not in ["PTS", "REB", "AST", "BLK", "STL", "TOV"]:
        raise ValueError(f"Unknown statistic: {stat}")

    if not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100.")

    player_info = players.find_players_by_full_name(player_name)

    if not player_info:
        raise ValueError(f"No player found for {player_name}")

    if len(player_info) > 1:
        raise ValueError(f"Multiple players found for {player_name}")

    player_id = player_info[0]["id"]

    game_log = PlayerGameLog(
        player_id=player_id,
        season=season,
        season_type_all_star=season_type,
        timeout=15
    )

    df = game_log.get_data_frames()[0]

    if df.empty:
        raise ValueError("No games found for this player.")

    df["GAME_DATE"] = pd.to_datetime(
        df["GAME_DATE"]
    )

    df[stat] = pd.to_numeric(df[stat])
    df = df.dropna(subset=[stat])

    if df.empty:
        raise ValueError("No games with the requested statistic.")

    df = df.sort_values(by="GAME_DATE", ascending=False)

    recent_games = df.head(limit).copy()
    previous_games = df.iloc[limit:limit * 2]

    recent_average = float(recent_games[stat].mean())

    previous_average = None
    average_change = None

    if len(previous_games) == limit:
        previous_average = float(previous_games[stat].mean())
        average_change = recent_average - previous_average

    recent_games["GAME_DATE"] = (
        recent_games["GAME_DATE"].dt.strftime("%Y-%m-%d")
    )

    return {
        "player": player_info[0]["full_name"],
        "stat": stat,
        "requested_games": limit,
        "games_analyzed": len(recent_games),
        "average": round(recent_average, 2),
        "maximum": float(recent_games[stat].max()),
        "minimum": float(recent_games[stat].min()),
        "standard_deviation": round(
            float(recent_games[stat].std(ddof=0)), 2
        ),
        "previous_average": previous_average,
        "average_change": average_change,
        "game_log": recent_games[
            ["GAME_DATE", "MATCHUP", stat]
        ].to_dict(orient="records")
    }
@mcp.tool(
    name="get_player_trend_analysis",
    description=get_player_trend_analysis.__doc__
)
async def get_player_trend_analysis_mcp(
    player_name: str,
    season: str,
    stat: str,
    limit: int,
    season_type: str
):
    return await asyncio.to_thread(
        get_player_trend_analysis,
        player_name,
        season,
        stat,
        limit,
        season_type
    )
    

# TODO: Write a resource for NBA Team Directory

@mcp.resource("nba://teams", mime_type="application/json")
def get_nba_teams() -> str:
    return json.dumps(teams.get_teams())


# TODO: Write a resource to describe what each statistic category means

@mcp.resource("nba://stats/glossary", mime_type ="application/json")
def get_stats_glossary() -> str:
    glossary = {
        "PTS": "Points scored by the player.",
        "REB": "Total rebounds (offensive + defensive) by the player.",
        "AST": "Assists made by the player.",
        "BLK": "Blocks made by the player.",
        "STL": "Steals made by the player.",
        "TOV": "Turnovers committed by the player."
    }
    return json.dumps(glossary)
# TODO: Write a prompt that gives a scouting report of a player 

@mcp.prompt(name="player_scouting_report")
def player_scouting_report(
    player_name: str,
    season: str,
    limit: int,
    season_type: str
) -> str:
    return f"""
    Generate a scouting report for {player_name}
    using their last {limit} games of the
    {season} {season_type}.

    Use the get_player_trend_analysis tool to analyze
    points, rebounds, and assists.

    Include:
    1. Recent statistical averages.
    2. Performance consistency.
    3. Changes compared to previous games.
    4. Statistically supported strengths and weaknesses.

    Do not fabricate statistics.
    """


if __name__ == "__main__":
    mcp.run(transport="stdio")
