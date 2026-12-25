"""Failure-path lifecycle checks for the local Streamable HTTP server."""
import os
import socket
import tempfile
import threading
import unittest
from unittest.mock import patch

import uvicorn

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


class MCPServerLifecycleTests(unittest.TestCase):
    def test_bind_failure_exits_without_claiming_server_started_or_closing_owner_socket(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as occupied:
            occupied.bind(("127.0.0.1", 0))
            occupied.listen(1)
            port = occupied.getsockname()[1]

            with tempfile.TemporaryDirectory() as workspace:
                with patch.dict(os.environ, {"AEX_WORKSPACE_PATH": workspace}):
                    app = create_server(StubService()).streamable_http_app(host="127.0.0.1")

            server = uvicorn.Server(
                uvicorn.Config(app, host="127.0.0.1", port=port, log_level="critical")
            )
            errors = []

            def run_server():
                try:
                    server.run()
                except BaseException as exc:
                    # Uvicorn may use SystemExit for a bind failure. Capture it in
                    # the worker so unittest can assert deterministic cleanup.
                    errors.append(exc)

            thread = threading.Thread(target=run_server, daemon=True)
            thread.start()
            thread.join(timeout=10)

            self.assertFalse(thread.is_alive(), "failed startup left a worker thread running")
            self.assertFalse(server.started, "server must not report started after bind failure")
            self.assertGreaterEqual(occupied.fileno(), 0, "the socket owned by the test was closed")
            self.assertEqual(occupied.getsockname(), ("127.0.0.1", port))
            self.assertTrue(errors or not server.started)


if __name__ == "__main__":
    unittest.main()
