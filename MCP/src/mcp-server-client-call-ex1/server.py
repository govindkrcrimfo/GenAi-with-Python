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
    return f'Hello {name}, Welcome to telusko! How are you doing today?'


if __name__ == "__main__":
    mcp.run(transport='stdio', show_banner=False)
