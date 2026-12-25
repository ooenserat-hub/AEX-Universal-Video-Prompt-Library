"""Threaded workspace operation regression tests."""
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from aex_bridge.production import ProductionWorkspace


class WorkspaceConcurrencyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.workspace = ProductionWorkspace(Path(self.temp.name) / "workspace")
        self.project = self.workspace.create_project("Concurrency fixture")
        self.project_id = self.project["project_id"]

    def test_concurrent_scene_additions_do_not_lose_updates(self):
        scene_numbers = list(range(1, 25))

        def add(number):
            return self.workspace.add_scene(
                self.project_id, number, f"Scene {number}", "Synthetic fixture"
            )

        with ThreadPoolExecutor(max_workers=12) as pool:
            list(pool.map(add, scene_numbers))

        project = self.workspace.get_project(self.project_id)
        self.assertEqual(
            [scene["scene_number"] for scene in project["scenes"]],
            scene_numbers,
        )
        self.assertEqual(project["status"], "in_production")

    def test_concurrent_prompt_saves_preserve_each_scene_update(self):
        for number in (1, 2, 3, 4):
            self.workspace.add_scene(
                self.project_id, number, f"Scene {number}", "Synthetic fixture"
            )

        def save(number):
            return self.workspace.save_scene_prompts(
                self.project_id,
                number,
                f"Image prompt {number}",
                f"Video prompt {number}",
            )

        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(save, (1, 2, 3, 4)))

        project = self.workspace.get_project(self.project_id)
        self.assertEqual(len(project["scenes"]), 4)
        for scene in project["scenes"]:
            number = scene["scene_number"]
            self.assertEqual(scene["image_prompt"], f"Image prompt {number}")
            self.assertEqual(scene["video_prompt"], f"Video prompt {number}")
            self.assertEqual(scene["status"], "prompts_ready")
        self.assertFalse(project["approval"]["generation"])


if __name__ == "__main__":
    unittest.main()
