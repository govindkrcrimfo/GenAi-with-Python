
from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_openai import ChatOpenAI
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from pathlib import Path
import sys
import asyncio

load_dotenv()

SERVER_PATH = Path(__file__).parent / "server.py"


async def main():

    # Create an MCP client and configure it to connect to the greeting MCP server
    client = MultiServerMCPClient({
        "greeting": {                      # Logical name of the MCP server
        "transport": "stdio",           # Communicate using standard input/output
        "command": sys.executable,      # Use the current Python interpreter to run the server
        "args": [str(SERVER_PATH)]      # Pass the server.py file path as an argument
         }
    })

    tools = await client.get_tools()  # Fetch available tools from MCP server

    llm = ChatOpenAI(model="gpt-4o-mini")

    llm_with_tools = llm.bind_tools(tools=tools)  # Make MCP tools available to LLM

    messages = [
        HumanMessage(content="Greet  Govind !!")
    ]

    # LLM decides which tool(s) to call and generates the required arguments (does not execute tools)
    response = await llm_with_tools.ainvoke(messages)

    messages.append(
        AIMessage(
            content=response.content,
            tool_calls=response.tool_calls
        )
    )

    # Map tool names to their corresponding tool objects
    tools_by_name = {tool.name: tool for tool in tools}

    # Execute the tools requested by the LLM
    for tool_call in response.tool_calls:

        tool = tools_by_name[tool_call["name"]]

        result = await tool.ainvoke(tool_call["args"])  # Execute MCP tool asynchronously

        tool_output = result[0]["text"]

        print(tool_output)

        # Send tool execution result back to LLM
        messages.append(
            ToolMessage(
                content=tool_output,
                tool_call_id=tool_call["id"]
            )
        )

    # LLM generates final response using tool results
    final_response = await llm_with_tools.ainvoke(messages)

    print(final_response.content)


if __name__ == "__main__":
    asyncio.run(main())
