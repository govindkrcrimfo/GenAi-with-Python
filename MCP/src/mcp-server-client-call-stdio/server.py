import os
import sys
from dotenv import load_dotenv
from langchain_openai import OpenAI
from fastmcp import FastMCP

# Create an MCP server with the given name
mcp = FastMCP('FirstMCPServer')  
@mcp.tool
def greet(name:str)->str:
    '''This is Greet Tool, and based on the name, it going to greet the user'''
    return f'Hello {name}, Welcome to Tech World ! How are you doing today?'

if __name__ == "__main__":  # Execute only when this file is run directly
    mcp.run(
        transport='stdio',       # Use STDIO (stdin/stdout) for MCP client-server communication
        show_banner=False        # Hide the FastMCP startup banner
    )
