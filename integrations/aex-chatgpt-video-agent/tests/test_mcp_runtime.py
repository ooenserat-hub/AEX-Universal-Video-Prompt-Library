"""Smoke-test MCP SDK construction and the local HTTP transport boundary."""
import os
import tempfile
import unittest
from unittest.mock import Mock, patch

from mcp.server import MCPServer

from aex_bridge.server import create_server, main


class MCPRuntimeTests(unittest.TestCase):
    def test_server_constructs_with_installed_mcp_sdk(self):
        # A stub service is sufficient because no tool is invoked in this smoke test.
        with tempfile.TemporaryDirectory() as workspace_dir:
            with patch.dict(os.environ, {"AEX_WORKSPACE_PATH": workspace_dir}):
                server = create_server(service=object())
        self.assertIsInstance(server, MCPServer)

    def test_streamable_http_is_bound_to_loopback_and_configured_port(self):
        server = Mock()
        with tempfile.TemporaryDirectory() as workspace_dir:
            env = {
                "AEX_WORKSPACE_PATH": workspace_dir,
                "AEX_MCP_TRANSPORT": "streamable-http",
                "AEX_MCP_PORT": "18765",
            }
            with patch.dict(os.environ, env):
                with patch("aex_bridge.server.build_service", return_value=object()):
                    with patch("aex_bridge.server.create_server", return_value=server):
                        main()
        server.run.assert_called_once_with(
            transport="streamable-http", host="127.0.0.1", port=18765
        )

    def test_streamable_http_rejects_out_of_range_port(self):
        server = Mock()
        with tempfile.TemporaryDirectory() as workspace_dir:
            env = {
                "AEX_WORKSPACE_PATH": workspace_dir,
                "AEX_MCP_TRANSPORT": "streamable-http",
                "AEX_MCP_PORT": "80",
            }
            with patch.dict(os.environ, env):
                with patch("aex_bridge.server.build_service", return_value=object()):
                    with patch("aex_bridge.server.create_server", return_value=server):
                        with self.assertRaisesRegex(ValueError, "AEX_MCP_PORT"):
                            main()
        server.run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
