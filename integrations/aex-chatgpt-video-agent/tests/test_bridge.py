import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from aex_bridge.catalog import CatalogError, SourceCatalog, SourceIntegrityError, SourcePathError, git_blob_sha
from aex_bridge.production import (MAX_PROJECT_SCENES, InvalidProjectData,
                                   ProductionWorkspace)


class CatalogTests(unittest.TestCase):
    def test_git_blob_sha_matches_git_object_format(self):
        data = b"hello\n"
        self.assertEqual(git_blob_sha(data), hashlib.sha1(b"blob 6\0" + data).hexdigest())


    def test_catalog_rejects_oversized_manifest_before_parsing(self):
        with tempfile.TemporaryDirectory() as td:
            manifest = Path(td) / "manifest.json"
            manifest.write_bytes(b" " * 129)
            with patch("aex_bridge.catalog.MAX_MANIFEST_BYTES", 128):
                with self.assertRaisesRegex(CatalogError, "1 MiB size limit"):
                    SourceCatalog(td, manifest)

    def test_catalog_rejects_manifest_entry_overflow(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            manifest = root / "manifest.json"
            payload = {
                "schema": "AEX-CHATGPT-VIDEO-AGENT-SOURCE-MANIFEST-V1",
                "source_repository": "fixture/aex", "source_commit": "abc123",
                "access_mode": "READ_ONLY",
                "files": [{"path": f"{index}.md", "role": f"role-{index}"} for index in range(2)],
            }
            manifest.write_text(json.dumps(payload), encoding="utf-8")
            with patch("aex_bridge.catalog.MAX_MANIFEST_ENTRIES", 1):
                with self.assertRaisesRegex(CatalogError, "maximum of 1 entries"):
                    SourceCatalog(root, manifest)

    def test_catalog_rejects_oversized_source_before_integrity_hashing(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            content = "x" * 17
            (root / "prompt.md").write_text(content, encoding="utf-8")
            manifest = root / "manifest.json"
            payload = {
                "schema": "AEX-CHATGPT-VIDEO-AGENT-SOURCE-MANIFEST-V1",
                "source_repository": "fixture/aex", "source_commit": "abc123",
                "access_mode": "READ_ONLY",
                "files": [{"path": "prompt.md", "role": "scene_image",
                           "git_blob_sha": git_blob_sha(content.encode())}],
            }
            manifest.write_text(json.dumps(payload), encoding="utf-8")
            catalog = SourceCatalog(root, manifest)
            with patch("aex_bridge.catalog.MAX_SOURCE_FILE_BYTES", 16):
                with self.assertRaisesRegex(CatalogError, "1 MiB size limit"):
                    catalog.read_text("prompt.md")

    def test_catalog_reads_allowlisted_pinned_file(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            payload = "trusted prompt\n"
            (root / "prompt.md").write_text(payload, encoding="utf-8")
            manifest = {"schema": "AEX-CHATGPT-VIDEO-AGENT-SOURCE-MANIFEST-V1",
                "source_repository": "example/aex", "source_commit": "abc123",
                "access_mode": "READ_ONLY", "files": [{"path": "prompt.md",
                "role": "scene_image", "git_blob_sha": git_blob_sha(payload.encode())}]}
            path = root / "manifest.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            self.assertEqual(SourceCatalog(root, path).read_text("prompt.md"), payload)

    def test_catalog_rejects_non_object_manifest_root(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            manifest = root / "manifest.json"
            manifest.write_text("[]", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "root must be an object"):
                SourceCatalog(root, manifest)

    def test_catalog_rejects_malformed_entries_duplicate_roles_and_blob_ids(self):
        cases = (
            ({"files": {}}, "files must be a list"),
            ({"files": ["not-an-object"]}, "entry 0 must be an object"),
            ({"files": [{"path": "one.md", "role": "same"},
                        {"path": "two.md", "role": "same"}]}, "Duplicate manifest role"),
            ({"files": [{"path": "one.md", "role": "one", "git_blob_sha": "bad"}]},
             "Invalid Git blob SHA"),
            ({"files": [{"path": "C:/outside.md", "role": "one"}]},
             "Unsafe manifest path"),
        )
        for values, message in cases:
            with self.subTest(message=message), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                manifest = root / "manifest.json"
                payload = {
                    "schema": "AEX-CHATGPT-VIDEO-AGENT-SOURCE-MANIFEST-V1",
                    "source_repository": "fixture/aex",
                    "source_commit": "fixture-commit",
                    "access_mode": "READ_ONLY",
                    "files": [],
                }
                payload.update(values)
                manifest.write_text(json.dumps(payload), encoding="utf-8")
                with self.assertRaisesRegex(RuntimeError, message):
                    SourceCatalog(root, manifest)

    def test_catalog_rejects_non_text_lookup_paths(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            path = root / "manifest.json"
            path.write_text(json.dumps({
                "schema": "AEX-CHATGPT-VIDEO-AGENT-SOURCE-MANIFEST-V1",
                "source_repository": "fixture/aex", "source_commit": "abc123",
                "access_mode": "READ_ONLY", "files": [],
            }), encoding="utf-8")
            catalog = SourceCatalog(root, path)
            with self.assertRaises(SourcePathError):
                catalog.read_text([])

    def test_catalog_rejects_unlisted_path(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            path = root / "manifest.json"
            path.write_text(json.dumps({"schema": "AEX-CHATGPT-VIDEO-AGENT-SOURCE-MANIFEST-V1",
                "source_repository": "example/aex", "source_commit": "abc123",
                "access_mode": "READ_ONLY", "files": []}), encoding="utf-8")
            with self.assertRaises(SourcePathError):
                SourceCatalog(root, path).read_text("secret.txt")

    def test_catalog_detects_pinned_content_change(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "prompt.md").write_text("changed", encoding="utf-8")
            manifest = {"schema": "AEX-CHATGPT-VIDEO-AGENT-SOURCE-MANIFEST-V1",
                "source_repository": "example/aex", "source_commit": "abc123",
                "access_mode": "READ_ONLY", "files": [{"path": "prompt.md",
                "role": "scene_image", "git_blob_sha": "0" * 40}]}
            path = root / "manifest.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(SourceIntegrityError):
                SourceCatalog(root, path).read_text("prompt.md")


class ProductionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.workspace = ProductionWorkspace(Path(self.temp.name) / "workspace")
        self.project = self.workspace.create_project("Unit test project")
        self.project_id = self.project["project_id"]

    def tearDown(self):
        self.temp.cleanup()

    def add_prompted_scene(self):
        self.workspace.add_scene(self.project_id, 1, "Opening", "A sunrise", 5)
        self.workspace.save_scene_prompts(self.project_id, 1, "Still prompt", "Motion prompt")


    def test_scene_count_limit_rejects_addition_without_writing(self):
        full_project = {
            "scenes": [{"scene_number": number} for number in range(1, MAX_PROJECT_SCENES + 1)]
        }
        with patch.object(self.workspace, "_read", return_value=full_project), \
             patch.object(self.workspace, "_write") as write:
            with self.assertRaisesRegex(InvalidProjectData, "cannot contain more than"):
                self.workspace.add_scene(
                    self.project_id, MAX_PROJECT_SCENES + 1, "Purpose", "Description"
                )
            write.assert_not_called()

    def test_oversized_project_file_is_rejected_before_json_parsing(self):
        with patch("aex_bridge.production.MAX_PROJECT_FILE_BYTES", 128):
            self.path = self.workspace.root / f"{self.project_id}.json"
            self.path.write_bytes(b" " * 129)
            with self.assertRaisesRegex(InvalidProjectData, "64 MiB size limit"):
                self.workspace.get_project(self.project_id)

    def test_oversized_project_write_is_rejected(self):
        with patch("aex_bridge.production.MAX_PROJECT_FILE_BYTES", 128):
            project = {"project_id": self.project_id, "payload": "x" * 129}
            with self.assertRaisesRegex(InvalidProjectData, "64 MiB size limit"):
                self.workspace._write(project)

    def test_create_and_add_scene(self):
        self.workspace.add_scene(self.project_id, 1, "Opening", "A sunrise", 5)
        self.assertEqual(len(self.workspace.get_project(self.project_id)["scenes"]), 1)

    def test_unhashable_api_enum_values_raise_invalid_project_data(self):
        with self.assertRaises(InvalidProjectData):
            self.workspace.create_project("Bad format", format=[])
        self.workspace.add_scene(self.project_id, 1, "Opening", "A sunrise", 5)
        with self.assertRaises(InvalidProjectData):
            self.workspace.register_scene_asset(self.project_id, 1, [], "asset.png")
        with self.assertRaises(InvalidProjectData):
            self.workspace.record_scene_status(self.project_id, 1, [])
        with self.assertRaises(InvalidProjectData):
            self.workspace.set_scene_quality(self.project_id, 1, [], [], [])
        with self.assertRaises(InvalidProjectData):
            self.workspace.set_project_quality(self.project_id, [], [], [])

    def test_duplicate_scene_number_rejected(self):
        self.workspace.add_scene(self.project_id, 1, "Opening", "A sunrise", 5)
        with self.assertRaises(InvalidProjectData):
            self.workspace.add_scene(self.project_id, 1, "Duplicate", "Another scene", 5)

    def test_directory_only_asset_paths_rejected_before_workspace_writes(self):
        self.workspace.add_scene(self.project_id, 1, "Opening", "A sunrise", 5)
        for path in (".", "./"):
            with self.subTest(path=path):
                with self.assertRaises(InvalidProjectData):
                    self.workspace.register_scene_asset(self.project_id, 1, "image", path)
        self.assertEqual(self.workspace.get_project(self.project_id)["scenes"][0]["assets"], [])

    def test_path_traversal_rejected(self):
        self.workspace.add_scene(self.project_id, 1, "Opening", "A sunrise", 5)
        with self.assertRaises(InvalidProjectData):
            self.workspace.register_scene_asset(self.project_id, 1, "image", "../../outside.png")

    def test_whitespace_asset_description_is_normalized_without_corrupting_project(self):
        self.workspace.add_scene(self.project_id, 1, "Opening", "A sunrise", 5)
        saved = self.workspace.register_scene_asset(
            self.project_id, 1, "image", "assets/blank-description.png", "   \t  "
        )
        self.assertEqual(saved["scenes"][0]["assets"][0]["description"], "")
        loaded = self.workspace.get_project(self.project_id)
        self.assertEqual(loaded["scenes"][0]["assets"][0]["description"], "")

    def test_edit_plan_rejects_more_than_validator_limit_before_writing(self):
        sequence = list(range(1, 10002))
        fake_project = {
            "scenes": [{"scene_number": number} for number in sequence],
            "updated_at": "2026-12-25T00:00:00+00:00",
        }
        with patch.object(self.workspace, "_read", return_value=fake_project), \
             patch.object(self.workspace, "_write") as write:
            with self.assertRaises(InvalidProjectData):
                self.workspace.set_edit_plan(self.project_id, sequence)
            write.assert_not_called()

    def test_windows_drive_asset_paths_rejected_at_registration(self):
        self.workspace.add_scene(self.project_id, 1, "Opening", "A sunrise", 5)
        for unsafe_path in ("C:/outside.png", "D:\\\\outside.png"):
            with self.subTest(path=unsafe_path):
                with self.assertRaises(InvalidProjectData):
                    self.workspace.register_scene_asset(
                        self.project_id, 1, "image", unsafe_path
                    )

    def test_backslash_asset_paths_rejected_at_registration(self):
        self.workspace.add_scene(self.project_id, 1, "Opening", "A sunrise", 5)
        with self.assertRaises(InvalidProjectData):
            self.workspace.register_scene_asset(
                self.project_id, 1, "image", "assets\\\\outside.png"
            )


    def test_scene_quality_rejects_excessive_check_count_without_writing(self):
        self.workspace.add_scene(self.project_id, 1, "Opening", "A sunrise")
        with self.assertRaisesRegex(InvalidProjectData, "at most 50"):
            self.workspace.set_scene_quality(
                self.project_id, 1, "passed", ["ok"] * 51, []
            )
        saved = self.workspace.get_project(self.project_id)
        self.assertEqual(saved["scenes"][0]["quality_control"]["status"], "not_checked")

    def test_project_quality_rejects_excessive_check_count_without_writing(self):
        with self.assertRaisesRegex(InvalidProjectData, "at most 100"):
            self.workspace.set_project_quality(
                self.project_id, "passed", ["ok"] * 101, []
            )
        saved = self.workspace.get_project(self.project_id)
        self.assertEqual(saved["quality_control"]["status"], "not_started")

    def test_scene_quality_rejects_overlong_text_without_corrupting_project(self):
        self.workspace.add_scene(self.project_id, 1, "Opening", "A sunrise", 5)
        with self.assertRaises(InvalidProjectData):
            self.workspace.set_scene_quality(
                self.project_id, 1, "passed", ["x" * 2001], []
            )
        self.assertEqual(
            self.workspace.get_project(self.project_id)["scenes"][0]["quality_control"]["status"],
            "not_checked",
        )

    def test_project_quality_rejects_overlong_text_without_corrupting_project(self):
        with self.assertRaises(InvalidProjectData):
            self.workspace.set_project_quality(
                self.project_id, "passed", [], ["x" * 2001]
            )
        self.assertEqual(
            self.workspace.get_project(self.project_id)["quality_control"]["status"],
            "not_started",
        )

    def test_scene_asset_limit_rejects_overflow_without_corrupting_project(self):
        self.workspace.add_scene(self.project_id, 1, "Opening", "A sunrise", 5)
        project = self.workspace.get_project(self.project_id)
        project["scenes"][0]["assets"] = [
            {
                "asset_id": f"{index:032x}",
                "type": "image",
                "path": f"assets/{index}.png",
                "description": "",
                "registered_at": "2026-12-25T00:00:00+00:00",
            }
            for index in range(500)
        ]
        self.workspace._write(project)

        with self.assertRaises(InvalidProjectData):
            self.workspace.register_scene_asset(
                self.project_id, 1, "image", "assets/overflow.png"
            )

        saved = self.workspace.get_project(self.project_id)
        self.assertEqual(len(saved["scenes"][0]["assets"]), 500)
        self.assertEqual(
            saved["scenes"][0]["assets"][-1]["path"], "assets/499.png"
        )

    def test_approval_requires_prompts_and_exact_phrase(self):
        self.workspace.add_scene(self.project_id, 1, "Opening", "A sunrise", 5)
        with self.assertRaises(InvalidProjectData):
            self.workspace.mark_awaiting_approval(self.project_id)
        self.workspace.save_scene_prompts(self.project_id, 1, "Still prompt", "Motion prompt")
        self.workspace.mark_awaiting_approval(self.project_id)
        with self.assertRaises(InvalidProjectData):
            self.workspace.approve_generation(self.project_id, "yes")
        self.assertTrue(self.workspace.approve_generation(
            self.project_id, "APPROVE GENERATION")["approval"]["generation"])

    def test_post_generation_status_requires_registered_asset(self):
        self.add_prompted_scene()
        with self.assertRaises(InvalidProjectData):
            self.workspace.record_scene_status(self.project_id, 1, "generated")

    def test_handoff_never_executes_generation(self):
        self.add_prompted_scene()
        handoff = self.workspace.build_handoff(self.project_id)
        self.assertEqual(handoff["execution_status"], "NOT_EXECUTED_BY_THIS_BRIDGE")
        self.assertFalse(handoff["publishing_authorized"])


if __name__ == "__main__":
    unittest.main()
