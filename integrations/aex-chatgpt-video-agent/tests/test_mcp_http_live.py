"""Wire-level loopback test for the MCP Streamable HTTP endpoint.

The test starts a real Uvicorn listener on an ephemeral loopback port, performs
an MCP initialize/list-tools/call-tool exchange, and always shuts the listener
down. It does not access the AEX upstream repository or any external provider.
"""
import asyncio
import json
import os
import socket
import tempfile
import threading
import time
import unittest

import uvicorn
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamable_http_client

from aex_bridge.server import create_server


class StubService:
    def source_info(self):
        return {"repository": "fixture/aex", "access_mode": "READ_ONLY"}

    def list_prompt_modules(self):
        return []

    def get_prompt_module(self, prompt_id):
        raise AssertionError("unexpected source read")

    def get_quality_rules(self):
        return {"fixture": True}


class StreamableHTTPWireTests(unittest.TestCase):
    def test_loopback_client_lists_and_calls_read_only_tool(self):
        async def exercise(endpoint):
            async with streamable_http_client(endpoint) as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as session:
                    initialized = await session.initialize()
                    self.assertIsNotNone(initialized.serverInfo)
                    tools = await session.list_tools()
                    names = {tool.name for tool in tools.tools}
                    self.assertIn("aex_source_info", names)
                    result = await session.call_tool("aex_source_info", {})
                    self.assertFalse(result.isError)
                    payload = json.loads(result.content[0].text)
                    self.assertEqual(payload["access_mode"], "READ_ONLY")

        with tempfile.TemporaryDirectory() as workspace:
            with patch_workspace(workspace):
                mcp_server = create_server(StubService())
        app = mcp_server.streamable_http_app(host="127.0.0.1")
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]

        config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error")
        server = uvicorn.Server(config)
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 10
            while not server.started and thread.is_alive() and time.monotonic() < deadline:
                time.sleep(0.05)
            self.assertTrue(server.started, "Uvicorn did not start on the loopback port")
            asyncio.run(exercise(f"http://127.0.0.1:{port}/mcp"))
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            self.assertFalse(thread.is_alive(), "Uvicorn listener did not shut down")


class patch_workspace:
    """Temporarily point the production workspace at a disposable directory."""
    def __init__(self, path):
        self.path = path
        self.previous = None

    def __enter__(self):
        self.previous = os.environ.get("AEX_WORKSPACE_PATH")
        os.environ["AEX_WORKSPACE_PATH"] = self.path

    def __exit__(self, *_):
        if self.previous is None:
            os.environ.pop("AEX_WORKSPACE_PATH", None)
        else:
            os.environ["AEX_WORKSPACE_PATH"] = self.previous


if __name__ == "__main__":
    unittest.main()
