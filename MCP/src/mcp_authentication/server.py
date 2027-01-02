import hmac  # compare_digest safely compares client secrets

from fastmcp import FastMCP
from fastmcp.server.auth import require_scopes
from fastmcp.server.auth.providers.jwt import JWTVerifier, RSAKeyPair
from fastmcp.server.dependencies import get_access_token
from starlette.requests import Request
from starlette.responses import JSONResponse

HOST = "127.0.0.1"
PORT = 8004

ISSUER = f"http://{HOST}:{PORT}"  # Identifies who issued the JWT
AUDIENCE = "secure-mcp-server"    # Identifies which server can accept it

TOKEN_LIFETIME_SECONDS = 60  # Token validity; increased for scope testing

# Generate RSA public/private key pair.
# Private key signs tokens; public key verifies tokens.
key_pair = RSAKeyPair.generate()


# Registered client credentials and their permitted scopes
REGISTERED_CLIENTS = {
    "reader-app": {
        "secret": "reader-secret",
        "allowed_scopes": ["app:read"],
    },
    "admin-app": {
        "secret": "admin-secret",
        "allowed_scopes": ["app:read", "db:reset"],
    },
}


# Configure JWT authentication for the MCP server
mcp = FastMCP(
    "Production-style Secure Server",
    auth=JWTVerifier(
        public_key=key_pair.public_key,
        issuer=ISSUER,
        audience=AUDIENCE,
    )
)


def error_response(error: str, status_code: int) -> JSONResponse:
    """Return an OAuth error response."""
    return JSONResponse(
        {"error": error},
        status_code=status_code
    )


def is_valid_client(client: dict | None, client_secret: str) -> bool:

    # Client ID must exist in our registered client dictionary
    if client is None:
        return False

    # Securely compare the received secret with the stored secret
    return hmac.compare_digest(
        client_secret.encode(),
        client["secret"].encode()
    )


# Only clients having app:read scope can execute this tool
@mcp.tool(auth=require_scopes("app:read"))
def greet(name: str) -> str:
    """Return a friendly greeting message."""
    return f"Hello, {name}! Welcome to the MCP class."


@mcp.tool(auth=require_scopes("app:read"))
def whoami() -> str:
    """Return the authenticated client's identity and scopes."""

    # Retrieve the access token associated with the current request
    token = get_access_token()

    return f"You are '{token.client_id}' with scopes {token.scopes}"


# Only clients having db:reset scope can execute this tool
@mcp.tool(auth=require_scopes("db:reset"))
def reset_database() -> str:
    """Reset the database. Requires db:reset permission."""

    print("[server] reset_database was called!")

    return "Database reset done."


# Custom OAuth token endpoint
@mcp.custom_route("/token", methods=["POST"])
async def issue_token(request: Request) -> JSONResponse:

    # Read the form data sent by the client
    form = await request.form()

    # 1. Validate the OAuth grant type
    if form.get("grant_type") != "client_credentials":
        return error_response("unsupported_grant_type", 400)

    # 2. Extract client ID and secret from the request
    client_id = str(form.get("client_id", ""))
    client_secret = str(form.get("client_secret", ""))

    # Find the registered client using its client ID
    client = REGISTERED_CLIENTS.get(client_id)

    # Validate whether the client ID and secret match
    if not is_valid_client(client, client_secret):
        return error_response("invalid_client", 401)

    # 3. Determine which scopes the client is requesting.
    # If no scope is supplied, grant all scopes allowed for that client.
    requested_scopes = (
        str(form.get("scope", "")).split()
        or client["allowed_scopes"]
    )

    # Make sure the client does not request unauthorized scopes
    for scope in requested_scopes:
        if scope not in client["allowed_scopes"]:
            return error_response("invalid_scope", 400)

    # 4. Generate a signed JWT access token using the private RSA key
    access_token = key_pair.create_token(
        subject=client_id,        # sub: identity of the client
        issuer=ISSUER,            # iss: token issuer
        audience=AUDIENCE,        # aud: intended recipient
        scopes=requested_scopes,  # Permissions granted to the client
        expires_in_seconds=TOKEN_LIFETIME_SECONDS  # exp: expiry time
    )

    # 5. Return the generated access token to the client
    return JSONResponse({
        "access_token": access_token,
        "token_type": "Bearer",
        "expires_in": TOKEN_LIFETIME_SECONDS,
        "scope": " ".join(requested_scopes)
    })


if __name__ == "__main__":

    # Start the MCP server with HTTP transport
    mcp.run(
        transport="http",
        host=HOST,
        port=PORT
    )


# ==========================================================
# COMPLETE SERVER FLOW
# ==========================================================
#
# 1. Server starts and generates an RSA public/private key pair.
#
# 2. Client sends credentials to the /token endpoint.
#
# 3. Server checks the grant_type.
#
# 4. Server checks whether the client_id exists in REGISTERED_CLIENTS.
#
# 5. Server compares the received client_secret with the stored secret.
#
# 6. Server checks which scopes the client is allowed to receive.
#
# 7. If all validations pass, the server generates a signed JWT
#    using the RSA PRIVATE KEY.
#
# 8. Server returns the JWT to the client.
#
# 9. Client sends the JWT to the MCP endpoint using Bearer authentication.
#
# 10. JWTVerifier checks the token signature using the PUBLIC KEY,
#     along with issuer, audience and token validity.
#
# 11. require_scopes() checks whether the token contains the
#     permission required by the requested MCP tool.
#
# 12. If all checks pass, the MCP tool executes.
#     Otherwise, the request is rejected.
#
# IMPORTANT:
# Client secrets are stored in REGISTERED_CLIENTS in this example.
# JWT tokens are generated when requested; they are not stored
# in a database or token dictionary in this implementation.
#
# The private key is generated in memory when the server starts.
# ==========================================================