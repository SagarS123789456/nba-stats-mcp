import asyncio
import argparse
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from core.gemini import Gemini
from core.gemini_chat import GeminiChat
from mcp_client import MCPClient

PROJECT_DIR = Path(__file__).resolve().parent
load_dotenv(PROJECT_DIR / ".env")

# The MCP SDK only inherits a small set of environment variables by default.
# Give the NBA server the same network settings as the terminal, but do not
# pass the Gemini API key or other unrelated secrets to the child process.
NETWORK_ENV_KEYS = {
    "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
    "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE", "SSL_CERT_FILE", "SSL_CERT_DIR",
    "NBA_API_PROXY",
}


def nba_network_env() -> dict[str, str]:
    return {
        name: value
        for name, value in os.environ.items()
        if name.upper() in NETWORK_ENV_KEYS
    }


async def main():
    parser = argparse.ArgumentParser(description="Gemini NBA MCP assistant")
    parser.add_argument(
        "--stdio", action="store_true",
        help="Launch the MCP server in its own Python subprocess instead of using the local in-memory transport.",
    )
    options = parser.parse_args()
    model = os.getenv("GEMINI_MODEL")
    if not model or not os.getenv("GEMINI_API_KEY"):
        raise RuntimeError("Set GEMINI_MODEL and GEMINI_API_KEY in .env first.")
    gemini = Gemini(model)

    local_server = None
    if not options.stdio:
        from mcp_server import mcp
        local_server = mcp

    async with MCPClient(
        command=sys.executable,
        args=["-u", str(PROJECT_DIR / "mcp_server.py")],
        env=nba_network_env(),
        in_process_server=local_server,
    ) as client:

        chat = GeminiChat(gemini, {"nba": client})

        transport = "stdio subprocess" if options.stdio else "local in-memory MCP"
        print(f"NBA assistant ready ({transport}). Type 'exit' to quit.")
        while True:
            try:
                query = input("You: ").strip()
            except EOFError:
                break

            if query.lower() == "exit":
                break
            if not query:
                continue

            try:
                print("\n" + await chat.run(query) + "\n")
            except Exception as exc:
                print(f"Request failed ({type(exc).__name__}): {exc}")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nGoodbye.")
