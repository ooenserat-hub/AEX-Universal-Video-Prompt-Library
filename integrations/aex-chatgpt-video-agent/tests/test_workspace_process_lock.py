"""Cross-instance and cross-process workspace locking regression tests."""
import tempfile
import unittest
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from aex_bridge.production import InvalidProjectData, ProductionWorkspace


def _add_scene_in_independent_process(workspace_root, project_id, number):
    # A fresh workspace instance is created inside each worker process.
    workspace = ProductionWorkspace(workspace_root)
    workspace.add_scene(
        project_id, number, f"Process scene {number}", "Synthetic process fixture"
    )
    return number


class WorkspaceProcessLockTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "workspace"
        self.workspace = ProductionWorkspace(self.root)
        self.project = self.workspace.create_project("Process-lock fixture")
        self.project_id = self.project["project_id"]

    def test_independent_processes_do_not_lose_scene_additions(self):
        scene_numbers = list(range(1, 17))
        with ProcessPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(
                _add_scene_in_independent_process,
                [str(self.root)] * len(scene_numbers),
                [self.project_id] * len(scene_numbers),
                scene_numbers,
            ))

        self.assertEqual(sorted(results), scene_numbers)
        project = self.workspace.get_project(self.project_id)
        self.assertEqual(
            [scene["scene_number"] for scene in project["scenes"]],
            scene_numbers,
        )

    def test_independent_instances_share_the_same_process_lock(self):
        scene_numbers = list(range(1, 13))

        def add(number):
            workspace = ProductionWorkspace(self.root)
            workspace.add_scene(
                self.project_id, number, f"Instance scene {number}", "Synthetic fixture"
            )

        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(add, scene_numbers))

        project = self.workspace.get_project(self.project_id)
        self.assertEqual(
            [scene["scene_number"] for scene in project["scenes"]],
            scene_numbers,
        )

    def test_process_lock_database_symlink_is_rejected(self):
        outside = Path(self.temp.name) / "outside.sqlite3"
        self.workspace._process_lock_path.unlink()
        self.workspace._process_lock_path.symlink_to(outside)

        with self.assertRaises(InvalidProjectData):
            self.workspace.get_project(self.project_id)

        self.assertFalse(outside.exists())


if __name__ == "__main__":
    unittest.main()
