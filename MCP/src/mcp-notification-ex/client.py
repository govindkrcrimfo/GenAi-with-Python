import asyncio
import sys
from pathlib import Path

from langchain_mcp_adapters.callbacks import Callbacks
from langchain_mcp_adapters.client import MultiServerMCPClient

SERVER_PATH = Path(__file__).parent / "stdio-server.py"  # started by the client (stdio)
SERVER_URL = "http://127.0.0.1:8001/mcp"  # already running (HTTP)

# Callback function to receive log messages from MCP server tools
async def on_log(params, context):
    print(f"LOG     : [{context.server_name} / {context.tool_name}]", params.data["msg"])


# Callback function to receive progress updates during tool execution
async def on_progress(progress, total, message, context):
    print(f"PROGRESS: [{context.server_name} / {context.tool_name}] {progress:.0f} / {total:.0f} - {message}")

async def main():

    # Configure connections to multiple MCP servers (one STDIO and one HTTP)
    client = MultiServerMCPClient(
        {
            "stdio_server": {
                "transport": "stdio",  # Client starts this server as a subprocess
                "command": sys.executable,  # Use the current Python interpreter
                "args": [str(SERVER_PATH)],  # Pass server.py as the script to execute
                "env": {"FASTMCP_LOG_LEVEL": "WARNING"},  # Hide less important server logs
            },
            "http_server": {
                "transport": "streamable_http",  # Connect to an already-running HTTP MCP server
                "url": SERVER_URL,
            },
        },
        # Register callbacks to receive tool logging and progress notifications
        callbacks=Callbacks(on_logging_message=on_log, on_progress=on_progress),
    )


    for server_name in ["stdio_server", "http_server"]:
        print(f"\n--- Calling do_work on {server_name} ---")

        tools = await client.get_tools(server_name=server_name)
        tools_by_name = {tool.name: tool for tool in tools}
        tool = tools_by_name["do_work"]

        result = await tool.ainvoke({})

        tool_output = result[0]["text"]
        print("RESULT  :", tool_output)


if __name__ == "__main__":
    asyncio.run(main())