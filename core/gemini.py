from google import genai
from google.genai import types
import os

class Gemini:
    def __init__(self, model: str):
        self.client = genai.Client(
            api_key=os.getenv("GEMINI_API_KEY"),
            http_options=types.HttpOptions(timeout=60_000),
        )
        self.model = model

    def chat(
        self,
        prompt: str | list[dict],
        tools: list[dict] | None = None,
        previous_interaction_id: str | None = None
    ):
        response = self.client.interactions.create(
            model=self.model,
            input=prompt,
            tools=tools,
            previous_interaction_id=previous_interaction_id,
            system_instruction=(
                "You are an NBA analytics assistant. Use available tools for current "
                "or season-specific statistics rather than guessing them. "
                "If a tool fails or the data is unavailable, explain that limitation; "
                "do not invent statistics or repeatedly retry a failed request."
            ),
        )
        return response
        
