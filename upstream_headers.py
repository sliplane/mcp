import httpx
from fastmcp.server.dependencies import get_http_headers

ALLOWED_HEADERS = {
    "accept",
    "accept-encoding",
    "connection",
    "content-length",
    "content-type",
    "host",
    "user-agent",
}


async def set_upstream_headers(request: httpx.Request) -> None:
    for name in list(request.headers):
        if name.lower() not in ALLOWED_HEADERS:
            del request.headers[name]
    request.headers["User-Agent"] = "sliplane-mcp"
    headers = get_http_headers(include={"authorization", "x-organization-id"})
    if auth := headers.get("authorization"):
        request.headers["Authorization"] = auth
    if org := headers.get("x-organization-id"):
        request.headers["X-Organization-ID"] = org
