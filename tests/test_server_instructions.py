import asyncio
import re
import unittest
from pathlib import Path

import httpx
from fastmcp import Client, FastMCP

ROOT = Path(__file__).resolve().parent.parent
INSTRUCTIONS = ROOT.joinpath("server_instructions.md").read_text(encoding="utf-8")

# Some clients truncate long server instructions; keep the always-on text short
# and put details in the sliplane_guide tool instead.
MAX_CHARS = 2000


class ServerInstructionsTest(unittest.TestCase):
    def test_instructions_are_short(self):
        self.assertLessEqual(len(INSTRUCTIONS), MAX_CHARS)

    def test_referenced_local_tools_exist(self):
        main_source = ROOT.joinpath("main.py").read_text(encoding="utf-8")
        for name in set(re.findall(r"`(sliplane_\w+)`", INSTRUCTIONS)):
            self.assertIn(f"def {name}(", main_source, name)

    def _server(self):
        spec = {
            "openapi": "3.0.0",
            "info": {"title": "test", "version": "1"},
            "paths": {},
        }
        return FastMCP.from_openapi(
            openapi_spec=spec,
            client=httpx.AsyncClient(base_url="http://test"),
            instructions=INSTRUCTIONS,
        )

    def test_sent_on_legacy_initialize(self):
        async def connect():
            async with Client(self._server(), mode="legacy") as client:
                return client.initialize_result.instructions

        self.assertEqual(asyncio.run(connect()), INSTRUCTIONS)

    def test_sent_on_modern_discover(self):
        async def connect():
            async with Client(self._server()) as client:
                return client.instructions

        self.assertEqual(asyncio.run(connect()), INSTRUCTIONS)


if __name__ == "__main__":
    unittest.main()
