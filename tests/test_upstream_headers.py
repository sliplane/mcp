import asyncio
import unittest

import httpx
from fastmcp import Client, FastMCP
from fastmcp.server.http import _current_http_request
from starlette.requests import Request

from upstream_headers import ALLOWED_HEADERS, set_upstream_headers

SPEC = {
    "openapi": "3.0.0",
    "info": {"title": "t", "version": "1"},
    "paths": {
        "/ping": {
            "get": {
                "operationId": "ping",
                "responses": {"200": {"description": "ok"}},
            }
        }
    },
}


def _incoming(headers):
    raw = [(k.lower().encode(), v.encode()) for k, v in headers.items()]
    return Request({"type": "http", "method": "POST", "path": "/", "headers": raw})


def _call_upstream(incoming_headers):
    seen = {}

    def handler(request):
        seen.update(request.headers)
        return httpx.Response(200, json={})

    async def run():
        upstream = httpx.AsyncClient(
            base_url="http://upstream",
            transport=httpx.MockTransport(handler),
            event_hooks={"request": [set_upstream_headers]},
        )
        mcp = FastMCP.from_openapi(openapi_spec=SPEC, client=upstream)
        token = _current_http_request.set(_incoming(incoming_headers))
        try:
            async with Client(mcp) as client:
                await client.call_tool("ping", {})
        finally:
            _current_http_request.reset(token)

    asyncio.run(run())
    return seen


class UpstreamHeadersTest(unittest.TestCase):
    def test_forwards_authorization_and_organization(self):
        seen = _call_upstream(
            {"Authorization": "Bearer abc", "X-Organization-ID": "org_1"}
        )
        self.assertEqual(seen["authorization"], "Bearer abc")
        self.assertEqual(seen["x-organization-id"], "org_1")

    def test_drops_other_incoming_headers(self):
        seen = _call_upstream(
            {
                "Authorization": "Bearer abc",
                "X-Custom": "value",
                "X-Forwarded-Host": "example.com",
                "Mcp-Protocol-Version": "2025-06-18",
            }
        )
        allowed = ALLOWED_HEADERS | {"authorization", "x-organization-id"}
        self.assertEqual(set(seen) - allowed, set())


if __name__ == "__main__":
    unittest.main()
