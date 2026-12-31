from fastmcp import FastMCP
import sys
# Create an MCP server with the given name
mcp = FastMCP("FirstMCPServer")

# Register a Python function as an MCP tool
@mcp.tool
def greet(name: str) -> str:
    """Greet the user by name."""
    return f"Hello {name}, Welcome to Tech World ! How are you doing today?"


if __name__ == "__main__":

    # Start the MCP server using STDIO communication
    mcp.run(
        transport="stdio",
        show_banner=False
    )