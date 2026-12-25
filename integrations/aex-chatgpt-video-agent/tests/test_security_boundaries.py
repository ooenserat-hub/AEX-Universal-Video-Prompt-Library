"""Security regression tests for source and workspace filesystem boundaries."""
import json
import tempfile
import unittest
from pathlib import Path

from aex_bridge.catalog import SourceCatalog, SourcePathError
from aex_bridge.production import InvalidProjectData, ProductionWorkspace


class SourceCatalogBoundaryTests(unittest.TestCase):
    def test_manifested_symlink_cannot_read_outside_checkout(self):
        with tempfile.TemporaryDirectory() as td, tempfile.TemporaryDirectory() as outside:
            root = Path(td)
            secret = Path(outside) / "secret.md"
            secret.write_text("outside secret", encoding="utf-8")
            link = root / "allowed.md"
            try:
                link.symlink_to(secret)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"symlinks unavailable: {exc}")

            manifest = root / "manifest.json"
            manifest.write_text(json.dumps({
                "schema": "AEX-CHATGPT-VIDEO-AGENT-SOURCE-MANIFEST-V1",
                "source_repository": "fixture/aex",
                "source_commit": "fixture",
                "access_mode": "READ_ONLY",
                "files": [{"path": "allowed.md", "role": "scene_image", "git_blob_sha": None}],
            }), encoding="utf-8")
            catalog = SourceCatalog(root, manifest)
            with self.assertRaises(SourcePathError):
                catalog.read_text("allowed.md")


class ProductionWorkspaceBoundaryTests(unittest.TestCase):
    def test_predictable_temp_symlink_cannot_redirect_project_write(self):
        with tempfile.TemporaryDirectory() as td, tempfile.TemporaryDirectory() as outside:
            workspace = ProductionWorkspace(Path(td) / "workspace")
            project = workspace.create_project("Security test")
            project_id = project["project_id"]
            external_file = Path(outside) / "must-not-change.json"
            external_file.write_text("sentinel", encoding="utf-8")
            planted_link = workspace.root / f"{project_id}.json.tmp"
            try:
                planted_link.symlink_to(external_file)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"symlinks unavailable: {exc}")

            workspace.update_brief(project_id, logline="safe update")

            self.assertEqual(external_file.read_text(encoding="utf-8"), "sentinel")
            self.assertTrue(planted_link.is_symlink())
            self.assertEqual(workspace.get_project(project_id)["brief"]["logline"], "safe update")

    def test_project_record_symlink_cannot_escape_workspace(self):
        with tempfile.TemporaryDirectory() as td, tempfile.TemporaryDirectory() as outside:
            workspace = ProductionWorkspace(Path(td) / "workspace")
            project = workspace.create_project("Symlink test")
            project_path = workspace.root / f"{project['project_id']}.json"
            external_record = Path(outside) / "external.json"
            external_record.write_text(json.dumps(project), encoding="utf-8")
            project_path.unlink()
            try:
                project_path.symlink_to(external_record)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"symlinks unavailable: {exc}")

            with self.assertRaises(InvalidProjectData):
                workspace.get_project(project["project_id"])


if __name__ == "__main__":
    unittest.main()
