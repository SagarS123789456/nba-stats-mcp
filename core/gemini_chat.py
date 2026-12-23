import asyncio
import json

from core.gemini import Gemini
from core.tools import ToolManager
from mcp_client import MCPClient
import shlex
from mcp import types

class GeminiChat:
    def __init__(
        self,
        gemini_service: Gemini,
        clients: dict[str, MCPClient]
    ):
        self.gemini_service = gemini_service
        self.clients = clients
        self.previous_interaction_id: str | None = None

    async def run(self, query: str) -> str:
        if query.startswith("/scout "):
            parts = shlex.split(query)
            
            if len(parts) != 5:
                raise ValueError("Provide a player, season, game limit, and season type.")
            _, player_name, season, limit, season_type = parts

            messages = await self.clients["nba"].get_prompt(
                "player_scouting_report",
                {
                    "player_name": player_name,
                    "season": season,
                    "limit": limit,
                    "season_type": season_type
                }
            )

            query = "\n".join(
                message.content.text
                for message in messages
                if isinstance(message.content, types.TextContent)
            )

            print("[MCP Prompt] player_scouting_report | Loaded successfully")
        
        elif query.startswith("@nba://"):
            parts = query.split(maxsplit=1)

            if len(parts) != 2:
                raise ValueError("Please provide a question after the resource.")

            resource_uri = parts[0][1:]
            question = parts[1]

            resource_data = await self.clients["nba"].read_resource(resource_uri)

            print(f"[MCP Resource] {resource_uri} | Loaded successfully")

            query = (
                f"Reference data from {resource_uri}:\n"
                f"{json.dumps(resource_data)}\n\n"
                f"User question: {question}"
            )
        
        tools = await ToolManager.get_gemini_tools(self.clients)
        

        # The Google SDK call is synchronous; keep the MCP event loop responsive
        # by running it in a worker thread while it waits for the model.
        response = await asyncio.to_thread(
            self.gemini_service.chat,
            prompt=query,
            tools=tools,
            previous_interaction_id=self.previous_interaction_id,
        )

        # A model may answer directly, request several tools in parallel, or
        # ask for additional tools after seeing the first results.
        max_tool_rounds = 5
        for round_number in range(max_tool_rounds + 1):
            steps = response.steps or []
            function_calls = [step for step in steps if step.type == "function_call"]

            if not function_calls:
                self.previous_interaction_id = response.id
                return response.output_text or "Gemini did not return a text answer."

            if round_number == max_tool_rounds:
                return "The tool-call limit was reached. Please try a more specific question."

            tool_results = []
            for step in function_calls:
                try:
                    result = await ToolManager.execute_tool(
                        self.clients,
                        step.name,
                        step.arguments,
                    )
                    if result is None:
                        raise RuntimeError("MCP returned no tool result.")
                    result_text = result.model_dump_json(exclude_none=True)
                    success = not result.isError
                except Exception as exc:
                    success = False
                    result_text = json.dumps({
                        "isError": True,
                        "message": f"The MCP tool could not complete ({type(exc).__name__}).",
                    })

                print(f"[MCP] {step.name} | Arguments: {step.arguments} | Success: {success}", flush=True)
                tool_results.append({
                    "type": "function_result",
                    "name": step.name,
                    "call_id": step.id,
                    "result": [
                        {
                            "type": "text",
                            "text": result_text,
                        }
                    ],
                })

            response = await asyncio.to_thread(
                self.gemini_service.chat,
                prompt=tool_results,
                tools=tools,
                previous_interaction_id=response.id,
            )

        return "The request ended without a final answer."
