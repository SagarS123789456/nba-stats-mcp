import sys
import json
from pydantic import AnyUrl
import asyncio
from typing import Optional, Any
from contextlib import AsyncExitStack
from datetime import timedelta
from urllib import response
from mcp import ClientSession, StdioServerParameters, types
from mcp.client.stdio import stdio_client
from mcp.server.fastmcp import FastMCP
from mcp.shared.memory import create_connected_server_and_client_session


class MCPClient:
    def __init__(
        self,
        command: str,
        args: list[str],
        env: Optional[dict] = None,
        *,
        in_process_server: FastMCP | None = None,
    ):
        self._command = command
        self._args = args
        self._env = env
        self._in_process_server = in_process_server
        self._session: Optional[ClientSession] = None
        self._exit_stack: AsyncExitStack = AsyncExitStack()

    async def connect(self):
        if self._in_process_server is not None:
            # Use the SDK's real MCP message streams, without spawning a second
            # Python process or invoking the tool function directly.
            self._session = await self._exit_stack.enter_async_context(
                create_connected_server_and_client_session(
                    self._in_process_server,
                    read_timeout_seconds=timedelta(seconds=45),
                )
            )
            return

        server_params = StdioServerParameters(
            command=self._command,
            args=self._args,
            env=self._env,
        )
        stdio_transport = await self._exit_stack.enter_async_context(
            stdio_client(server_params)
        )
        _stdio, _write = stdio_transport
        self._session = await self._exit_stack.enter_async_context(
            ClientSession(_stdio, _write, read_timeout_seconds=timedelta(seconds=45))
        )
        await self._session.initialize()

    def session(self) -> ClientSession:
        if self._session is None:
            raise ConnectionError(
                "Client session not initialized or cache not populated. Call connect_to_server first."
            )
        return self._session

    async def list_tools(self) -> list[types.Tool]:
        # TODO: Return a list of tools defined by the MCP server
        response = await self.session().list_tools()
        return response.tools
    
    async def list_resources(self) -> list[types.Resource]:
        response = await self.session().list_resources()
        return response.resources

    async def call_tool(
        self, tool_name: str, tool_input: dict
    ) -> types.CallToolResult | None:
        # TODO: Call a particular tool and return the result
        return await self.session().call_tool(
            tool_name, tool_input, read_timeout_seconds=timedelta(seconds=45)
        )

    async def list_prompts(self) -> list[types.Prompt]:
        response = await self.session().list_prompts()
        return response.prompts

    async def get_prompt(self, prompt_name: str, args: dict[str, str]):
        response = await self.session().get_prompt(
            prompt_name,
            arguments=args
        )
        return response.messages

    async def read_resource(self, uri: str) -> Any:
        response = await self.session().read_resource(AnyUrl(uri))
        content = response.contents[0]

        if isinstance(content, types.TextResourceContents):
            if content.mimeType == "application/json":
                return json.loads(content.text)
            return content.text
        raise ValueError("Unsupported resource content type.")

    async def cleanup(self):
        await self._exit_stack.aclose()
        self._session = None

    async def __aenter__(self):
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.cleanup()


# For testing
async def main():
    async with MCPClient(
        # If using Python without UV, update command to 'python' and remove "run" from args.
        command="uv",
        args=["run", "mcp_server.py"],
    ) as _client:
        pass


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    asyncio.run(main())
