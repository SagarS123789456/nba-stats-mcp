from mcp.server.fastmcp import FastMCP
from nba_api.stats.endpoints import LeagueDashPlayerStats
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

# TODO: Write a tool to edit a doc
# TODO: Write a resource to return all doc id's
# TODO: Write a resource to return the contents of a particular doc
# TODO: Write a prompt to rewrite a doc in markdown format
# TODO: Write a prompt to summarize a doc


if __name__ == "__main__":
    mcp.run(transport="stdio")
