"""Wire-level loopback test for the MCP Streamable HTTP endpoint."""
import asyncio
import json
import os
import socket
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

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
    def test_loopback_client_initializes_lists_tools_and_calls_read_only_tool(self):
        async def exercise(endpoint):
            async with streamable_http_client(endpoint) as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as session:
                    initialized = await session.initialize()
                    self.assertIsNotNone(initialized)
                    tools = await session.list_tools()
                    names = {tool.name for tool in tools.tools}
                    expected_tools = {
                        "aex_source_info", "aex_list_prompt_modules",
                        "aex_get_prompt_module", "aex_get_quality_rules",
                        "aex_create_production_project", "aex_add_production_scene",
                        "aex_save_scene_prompts", "aex_get_production_project",
                        "aex_prepare_production_handoff", "aex_request_generation_approval",
                        "aex_record_generation_approval", "aex_update_production_brief",
                        "aex_save_story", "aex_set_references",
                        "aex_update_production_settings", "aex_register_scene_asset",
                        "aex_record_scene_status", "aex_set_scene_quality",
                        "aex_set_project_quality", "aex_set_edit_plan",
                        "aex_export_production_manifest", "aex_generate_scene_asset",
                        "aex_render_project_video",
                    }
                    self.assertEqual(names, expected_tools)
                    result = await session.call_tool("aex_source_info", {})
                    self.assertFalse(result.is_error)
                    payload = json.loads(result.content[0].text)
                    self.assertEqual(payload["access_mode"], "READ_ONLY")

                    created = await session.call_tool(
                        "aex_create_production_project", {"title": "Loopback integration fixture"}
                    )
                    self.assertFalse(created.is_error)
                    project = json.loads(created.content[0].text)
                    project_id = project["project_id"]

                    added = await session.call_tool(
                        "aex_add_production_scene",
                        {"project_id": project_id, "scene_number": 1,
                         "purpose": "Opening", "visual_description": "A sunrise"},
                    )
                    self.assertFalse(added.is_error)
                    saved = await session.call_tool(
                        "aex_save_scene_prompts",
                        {"project_id": project_id, "scene_number": 1,
                         "image_prompt": "Warm sunrise", "video_prompt": "Slow cinematic pan",
                         "audio_prompt": "Soft morning ambience",
                         "negative_prompt": "No text or watermark",
                         "continuity_notes": "Keep the same sunrise palette"},
                    )
                    self.assertFalse(saved.is_error)
                    saved_project = json.loads(saved.content[0].text)
                    saved_scene = saved_project["scenes"][0]
                    self.assertEqual(saved_scene["audio_prompt"], "Soft morning ambience")
                    self.assertEqual(saved_scene["negative_prompt"], "No text or watermark")
                    self.assertEqual(saved_scene["continuity_notes"], "Keep the same sunrise palette")
                    requested = await session.call_tool(
                        "aex_request_generation_approval", {"project_id": project_id}
                    )
                    self.assertFalse(requested.is_error)
                    approved = await session.call_tool(
                        "aex_record_generation_approval",
                        {"project_id": project_id, "approval_phrase": "APPROVE GENERATION"},
                    )
                    self.assertFalse(approved.is_error)
                    changed = await session.call_tool(
                        "aex_update_production_brief",
                        {"project_id": project_id, "logline": "A revised premise"},
                    )
                    self.assertFalse(changed.is_error)
                    handoff = await session.call_tool(
                        "aex_prepare_production_handoff", {"project_id": project_id}
                    )
                    self.assertFalse(handoff.is_error)
                    handoff_payload = json.loads(handoff.content[0].text)
                    self.assertFalse(handoff_payload["generation_authorized"])
                    self.assertEqual(
                        handoff_payload["execution_status"], "NOT_EXECUTED_BY_THIS_BRIDGE"
                    )

        with tempfile.TemporaryDirectory() as workspace:
            with patch.dict(os.environ, {"AEX_WORKSPACE_PATH": workspace}):
                mcp_server = create_server(StubService())

            app = mcp_server.streamable_http_app(host="127.0.0.1")
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
                probe.bind(("127.0.0.1", 0))
                port = probe.getsockname()[1]

            server = uvicorn.Server(
                uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error")
            )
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

            # A clean shutdown must release the TCP port, not merely stop the thread.
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as released:
                released.bind(("127.0.0.1", port))



if __name__ == "__main__":
    unittest.main()
