import os
from pathlib import Path

import httpx
from fastmcp import FastMCP
from fastmcp.server.auth import AccessToken, RemoteAuthProvider, TokenVerifier
from fastmcp.server.dependencies import get_http_headers
from mcp.types import ToolAnnotations
from starlette.middleware import Middleware
from starlette.requests import Request
from starlette.responses import PlainTextResponse

from origin_lock import OriginLock
from preset_guide import get_preset_guide
from tool_annotations import annotate_openapi_component


MCP_BASE_URL = os.getenv("SLIPLANE_MCP_BASE_URL", "https://mcp.sliplane.io")
AUTH_SERVER_URL = os.getenv("SLIPLANE_AUTH_SERVER_URL", "https://api.sliplane.io")
SCOPES = ["full"]


class PassthroughTokenVerifier(TokenVerifier):
    """Require a bearer token; the Sliplane API validates it on forwarded calls."""

    async def verify_token(self, token: str) -> AccessToken | None:
        if token.strip():
            return AccessToken(token=token, client_id="sliplane-oauth", scopes=SCOPES)
        return None


async def forward_authorization(request: httpx.Request) -> None:
    headers = get_http_headers(include={"authorization", "x-organization-id"})
    if auth := headers.get("authorization"):
        request.headers["Authorization"] = auth
    if org := headers.get("x-organization-id"):
        request.headers["X-Organization-ID"] = org


client = httpx.AsyncClient(
    base_url="https://ctrl.sliplane.io/v0",
    timeout=60.0,
    event_hooks={"request": [forward_authorization]},
)

auth = RemoteAuthProvider(
    token_verifier=PassthroughTokenVerifier(required_scopes=SCOPES),
    authorization_servers=[AUTH_SERVER_URL],
    base_url=MCP_BASE_URL,
    scopes_supported=SCOPES,
    resource_name="Sliplane MCP Server",
)

SERVER_INSTRUCTIONS = (
    Path(__file__).parent.joinpath("server_instructions.md").read_text(encoding="utf-8")
)

openapi_spec = httpx.get("https://ctrl.sliplane.io/spec.json").json()

mcp = FastMCP.from_openapi(
    openapi_spec=openapi_spec,
    client=client,
    name="Sliplane API MCP Server",
    instructions=SERVER_INSTRUCTIONS,
    auth=auth,
    mcp_component_fn=annotate_openapi_component,
)

SLIPLANE_GUIDE = (
    Path(__file__).parent.joinpath("sliplane_guide.md").read_text(encoding="utf-8")
)


@mcp.tool(
    annotations=ToolAnnotations(
        title="Sliplane platform guide",
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    )
)
def sliplane_guide() -> str:
    """Comprehensive guide to the Sliplane platform: app hosting (servers, services, networking, volumes), managed PostgreSQL, and Object Storage - the mental model, key behaviors, limits, and pricing."""
    return SLIPLANE_GUIDE


@mcp.tool(
    annotations=ToolAnnotations(
        title="Sliplane preset guide",
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    )
)
def sliplane_preset_guide(preset_id: str | None = None) -> str:
    """Guide for deploying Sliplane presets through MCP.

    Call without an ID to list presets, with an ID for its exact settings,
    or with ``all`` for every setting.
    """
    return get_preset_guide(preset_id)


@mcp.custom_route("/health", methods=["GET"])
async def health(_: Request) -> PlainTextResponse:
    return PlainTextResponse("ok")


if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="0.0.0.0",
        port=8000,
        path="/",
        stateless_http=True,
        middleware=[
            Middleware(
                OriginLock,
                secret=os.getenv("ORIGIN_SECRET", ""),
                open_paths=("/health",),
            )
        ],
    )
