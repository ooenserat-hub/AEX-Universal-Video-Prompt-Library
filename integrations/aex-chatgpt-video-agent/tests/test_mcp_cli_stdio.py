"""End-to-end stdio test that launches the actual AEX MCP CLI process."""
import asyncio
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


class CLIRuntimeTests(unittest.TestCase):
    def test_cli_process_completes_mcp_handshake_and_source_info_call(self):
        async def exercise(project_root, source_root, manifest_path, workspace_root):
            env = os.environ.copy()
            env.update({
                "AEX_REPOSITORY_PATH": str(source_root),
                "AEX_SOURCE_MANIFEST": str(manifest_path),
                "AEX_WORKSPACE_PATH": str(workspace_root),
                "AEX_MCP_TRANSPORT": "stdio",
                "PYTHONPATH": str(project_root) + os.pathsep + env.get("PYTHONPATH", ""),
            })
            parameters = StdioServerParameters(
                command=sys.executable,
                args=["-m", "aex_bridge.server"],
                env=env,
            )
            async with stdio_client(parameters) as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as session:
                    initialized = await session.initialize()
                    self.assertIsNotNone(initialized)
                    listed = await session.list_tools()
                    names = {tool.name for tool in listed.tools}
                    self.assertIn("aex_source_info", names)
                    result = await session.call_tool("aex_source_info", {})
                    self.assertFalse(result.is_error)
                    payload = json.loads(result.content[0].text)
                    self.assertEqual(payload["repository"], "fixture/aex-cli")
                    self.assertEqual(payload["commit"], "fixture-commit")
                    self.assertEqual(payload["access_mode"], "READ_ONLY")

        project_root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source_root = root / "source"
            source_root.mkdir()
            manifest_path = root / "source_manifest.json"
            manifest_path.write_text(json.dumps({
                "schema": "AEX-CHATGPT-VIDEO-AGENT-SOURCE-MANIFEST-V1",
                "source_repository": "fixture/aex-cli",
                "source_commit": "fixture-commit",
                "access_mode": "READ_ONLY",
                "files": [],
            }), encoding="utf-8")
            workspace_root = root / "workspace"
            asyncio.run(exercise(project_root, source_root, manifest_path, workspace_root))
            self.assertTrue(workspace_root.is_dir())
            self.assertEqual(list(workspace_root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
