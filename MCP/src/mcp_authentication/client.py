import asyncio
import httpx  # HTTP library used to call the token endpoint
from langchain_mcp_adapters.client import MultiServerMCPClient

BASE_URL = "http://127.0.0.1:8004"
TOKEN_URL = f"{BASE_URL}/token"
MCP_URL = f"{BASE_URL}/mcp"


async def get_token(client_id: str, client_secret: str) -> str | None:

    # Credentials are sent to the server to request an access token
    form = {
        "grant_type": "client_credentials",
        "client_id": client_id,
        "client_secret": client_secret,
    }

    async with httpx.AsyncClient() as http:
        response = await http.post(TOKEN_URL, data=form)

    # If credentials are invalid, the server returns HTTP 401
    if response.status_code == 401:
        print("get_token -> REJECTED:", response.json()["error"])
        return None

    # Handle other unsuccessful token responses too
    if response.is_error:
        print("get_token -> REJECTED:", response.json())
        return None

    # Extract the JWT access token from the server response
    return response.json()["access_token"]


async def call_tool(token: str | None, tool_name: str, args: dict):

    # Configure the MCP server connection using Streamable HTTP
    connection = {
        "transport": "streamable_http",
        "url": MCP_URL
    }

    # Attach the access token to the HTTP Authorization header
    if token is not None:
        connection["headers"] = {
            "Authorization": f"Bearer {token}"
        }

    client = MultiServerMCPClient({"secure": connection})

    try:
        # Establish an MCP session and call the requested tool
        async with client.session("secure") as session:

            result = await session.call_tool(tool_name, args)

            status = "DENIED" if result.isError else "OK"

            print(f"{tool_name} -> {status}:", result.content[0].text)

    except Exception as error:

        # MCP client may wrap errors inside an ExceptionGroup
        real_error = (
            error.exceptions[0]
            if isinstance(error, BaseExceptionGroup)
            else error
        )

        print(
            f"{tool_name} -> REJECTED:",
            str(real_error).splitlines()[0]
        )


async def main():

    # 1. No token: Server should reject this unauthenticated request
    await call_tool(
        token=None,
        tool_name="greet",
        args={"name": "Govind"}
    )

    # 2. Reader client: Gets only app:read scope
    reader_token = await get_token(
        client_id="reader-app",
        client_secret="reader-secret"
    )

    await call_tool(
        token=reader_token,
        tool_name="greet",
        args={"name": "Govind"}
    )

    # 3. Reader tries to access an admin-only tool
    # This should fail because reader has no db:reset scope
    await call_tool(
        token=reader_token,
        tool_name="reset_database",
        args={}
    )

    # 4. Admin client: Gets app:read and db:reset scopes
    admin_token = await get_token(
        client_id="admin-app",
        client_secret="admin-secret"
    )

    await call_tool(
        token=admin_token,
        tool_name="reset_database",
        args={}
    )

    # 5. Wrong credentials: Token endpoint should reject the request
    invalid_token = await get_token(
        client_id="admin-app",
        client_secret="admin-secret1"
    )


if __name__ == "__main__":
    asyncio.run(main())


# ==========================================================
# COMPLETE CLIENT FLOW
# ==========================================================
#
# 1. Client sends client_id and client_secret to /token.
#
# 2. Server validates the client credentials.
#
# 3. If valid, server generates a JWT access token and returns it.
#
# 4. Client extracts the access_token from the response.
#
# 5. Client sends the JWT in the Authorization header:
#       Authorization: Bearer <access_token>
#
# 6. Client connects to the MCP server using Streamable HTTP.
#
# 7. Client requests an MCP tool such as greet or reset_database.
#
# 8. Server verifies the JWT and checks the required scopes.
#
# 9. If authorized, the tool executes. Otherwise, access is rejected.
#
# 10. Invalid client credentials result in no access token.
#
# IMPORTANT:
# The client does not generate or sign the JWT.
# The server generates it and the client only stores it temporarily
# in a Python variable and sends it with subsequent requests.
# ==========================================================