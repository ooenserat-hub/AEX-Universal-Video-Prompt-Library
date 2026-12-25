"""Smoke-test the real MCP SDK integration after installing project dependencies."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mcp.server import MCPServer

from aex_bridge.server import create_server


class MCPRuntimeTests(unittest.TestCase):
    def test_server_constructs_with_installed_mcp_sdk(self):
        # Server construction registers the decorated tool functions with the SDK.
        # A stub service is sufficient because no tool is invoked in this smoke test.
        with tempfile.TemporaryDirectory() as workspace_dir:
            with patch.dict(os.environ, {"AEX_WORKSPACE_PATH": workspace_dir}):
                server = create_server(service=object())
        self.assertIsInstance(server, MCPServer)


if __name__ == "__main__":
    unittest.main()
