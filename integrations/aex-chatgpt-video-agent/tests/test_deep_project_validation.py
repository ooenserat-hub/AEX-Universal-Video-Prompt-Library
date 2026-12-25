"""Deep persisted-project schema validation regression tests."""
import json
import tempfile
import unittest
from pathlib import Path

from aex_bridge.production import InvalidProjectData, ProductionWorkspace


class DeepProjectValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.workspace = ProductionWorkspace(Path(self.temp.name) / "workspace")
        self.project = self.workspace.create_project("Validation fixture")
        self.project_id = self.project["project_id"]
        self.path = self.workspace.root / f"{self.project_id}.json"

    def corrupt_and_assert_rejected(self, mutate):
        # Read the persisted JSON directly so deliberately corrupted records can
        # be written even when the workspace correctly rejects them on read.
        record = json.loads(self.path.read_text(encoding="utf-8"))
        mutate(record)
        self.path.write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaises(InvalidProjectData):
            self.workspace.get_project(self.project_id)

    def test_rejects_unhashable_enum_values_as_invalid_project_data(self):
        def with_scene(data):
            data["scenes"] = [{
                "scene_id": "fixture-scene", "scene_number": 1,
                "purpose": "Purpose", "visual_description": "Description",
                "estimated_duration_seconds": 5, "image_prompt": None,
                "video_prompt": None, "audio_prompt": None,
                "negative_prompt": None, "continuity_notes": None,
                "status": "planned", "assets": [],
                "quality_control": {"status": "not_checked", "checks": [], "issues": []},
                "created_at": "2026-12-25T00:00:00+00:00",
                "updated_at": "2026-12-25T00:00:00+00:00",
            }]
        mutations = (
            lambda data: data.update(status=[]),
            lambda data: data["story"].update(review_status=[]),
            lambda data: data["quality_control"].update(status=[]),
            lambda data: (with_scene(data), data["scenes"][0].update(status=[])),
            lambda data: (with_scene(data), data["scenes"][0]["quality_control"].update(status=[])),
            lambda data: (with_scene(data), data["scenes"][0].update(
                assets=[{"asset_id": "asset", "type": [], "path": "asset.png",
                         "description": "", "registered_at": "2026-12-25T00:00:00+00:00"}]
            )),
        )
        for mutate in mutations:
            with self.subTest(mutation=mutate):
                self.corrupt_and_assert_rejected(mutate)
                self.project = self.workspace.create_project("Fresh enum fixture")
                self.project_id = self.project["project_id"]
                self.path = self.workspace.root / f"{self.project_id}.json"

    def test_rejects_malformed_or_timezone_naive_timestamps(self):
        mutations = (
            lambda data: data.update(created_at="not-a-timestamp"),
            lambda data: data.update(updated_at="2026-12-25T10:00:00"),
        )
        for mutate in mutations:
            with self.subTest(mutation=mutate):
                self.corrupt_and_assert_rejected(mutate)
                self.project = self.workspace.create_project("Fresh timestamp fixture")
                self.project_id = self.project["project_id"]
                self.path = self.workspace.root / f"{self.project_id}.json"

        self.workspace.add_scene(self.project_id, 1, "Scene", "Description")
        self.corrupt_and_assert_rejected(
            lambda data: data["scenes"][0].update(created_at="yesterday")
        )
        self.project = self.workspace.create_project("Fresh asset timestamp fixture")
        self.project_id = self.project["project_id"]
        self.path = self.workspace.root / f"{self.project_id}.json"
        self.workspace.add_scene(self.project_id, 1, "Scene", "Description")
        self.workspace.register_scene_asset(self.project_id, 1, "image", "assets/frame.png")
        self.corrupt_and_assert_rejected(
            lambda data: data["scenes"][0]["assets"][0].update(registered_at="invalid")
        )

    def test_rejects_invalid_top_level_project_metadata(self):
        mutations = (
            lambda data: data.pop("title"),
            lambda data: data.update(format="unknown_format"),
            lambda data: data.update(format=[]),
            lambda data: data.update(language=""),
            lambda data: data.update(target_platform="x" * 81),
            lambda data: data.update(target_duration_seconds=True),
            lambda data: data.update(target_duration_seconds=3601),
            lambda data: data["policy"].update(aex_source_access="READ_WRITE"),
            lambda data: data["policy"].update(generation_execution="CONNECTED"),
            lambda data: data["policy"].update(publishing="ALLOWED"),
        )
        for mutate in mutations:
            with self.subTest(mutation=mutate):
                self.corrupt_and_assert_rejected(mutate)
                self.workspace = ProductionWorkspace(self.workspace.root)
                self.project = self.workspace.create_project("Fresh validation fixture")
                self.project_id = self.project["project_id"]
                self.path = self.workspace.root / f"{self.project_id}.json"

    def test_rejects_duplicate_scene_and_asset_ids(self):
        self.workspace.add_scene(self.project_id, 1, "First", "Description")
        self.workspace.add_scene(self.project_id, 2, "Second", "Description")
        self.corrupt_and_assert_rejected(
            lambda data: data["scenes"][1].update(
                scene_id=data["scenes"][0]["scene_id"]
            )
        )

        self.project = self.workspace.create_project("Asset identity fixture")
        self.project_id = self.project["project_id"]
        self.path = self.workspace.root / f"{self.project_id}.json"
        self.workspace.add_scene(self.project_id, 1, "Scene", "Description")
        self.workspace.register_scene_asset(self.project_id, 1, "image", "assets/one.png")
        self.workspace.register_scene_asset(self.project_id, 1, "image", "assets/two.png")
        self.corrupt_and_assert_rejected(
            lambda data: data["scenes"][0]["assets"][1].update(
                asset_id=data["scenes"][0]["assets"][0]["asset_id"]
            )
        )

    def test_rejects_invalid_scene_timestamps_and_status_notes(self):
        self.workspace.add_scene(self.project_id, 1, "Scene", "Description")
        for mutate in (
            lambda data: data["scenes"][0].update(created_at=""),
            lambda data: data["scenes"][0].update(updated_at=""),
            lambda data: data["scenes"][0].update(status_note="x" * 1001),
        ):
            with self.subTest(mutation=mutate):
                self.corrupt_and_assert_rejected(mutate)
                self.project = self.workspace.create_project("Fresh scene fixture")
                self.project_id = self.project["project_id"]
                self.path = self.workspace.root / f"{self.project_id}.json"
                self.workspace.add_scene(self.project_id, 1, "Scene", "Description")

    def test_rejects_wrong_brief_shape(self):
        self.corrupt_and_assert_rejected(lambda data: data.update(brief=[]))

    def test_rejects_invalid_nested_story_review_status(self):
        self.corrupt_and_assert_rejected(
            lambda data: data["story"].update(review_status="executed")
        )

    def test_rejects_duplicate_character_references_case_insensitively(self):
        def mutate(data):
            ref = {"name": "Hero", "description": "A hero", "reference_prompt": None, "asset_path": None}
            data["references"]["characters"] = [ref, dict(ref, name="hero")]
        self.corrupt_and_assert_rejected(mutate)

    def test_rejects_asset_path_traversal_and_absolute_paths(self):
        self.workspace.add_scene(self.project_id, 1, "Purpose", "Description")
        self.workspace.register_scene_asset(self.project_id, 1, "image", "assets/frame.png")
        self.corrupt_and_assert_rejected(
            lambda data: data["scenes"][0]["assets"][0].update(path="../outside.png")
        )

    def test_rejects_scene_assets_without_a_required_path(self):
        self.workspace.add_scene(self.project_id, 1, "Purpose", "Description")
        self.workspace.register_scene_asset(self.project_id, 1, "image", "assets/frame.png")
        for invalid_path in (None, "", ".", "./"):
            with self.subTest(path=invalid_path):
                self.corrupt_and_assert_rejected(
                    lambda data: data["scenes"][0]["assets"][0].update(path=invalid_path)
                )
                self.project = self.workspace.create_project("Fresh asset fixture")
                self.project_id = self.project["project_id"]
                self.path = self.workspace.root / f"{self.project_id}.json"
                self.workspace.add_scene(self.project_id, 1, "Purpose", "Description")
                self.workspace.register_scene_asset(
                    self.project_id, 1, "image", "assets/frame.png"
                )

    def test_rejects_reference_asset_path_traversal(self):
        def mutate(data):
            data["references"]["characters"] = [{
                "name": "Hero", "description": "A hero",
                "reference_prompt": None, "asset_path": "../outside.png",
            }]
        self.corrupt_and_assert_rejected(mutate)

    def test_rejects_edit_sequence_for_unknown_scene(self):
        self.corrupt_and_assert_rejected(
            lambda data: data["edit_plan"].update(sequence=[99])
        )

    def test_rejects_malformed_quality_payload(self):
        self.corrupt_and_assert_rejected(
            lambda data: data["quality_control"].update(checks="not-a-list")
        )

    def test_accepts_valid_nested_metadata_and_round_trips(self):
        self.workspace.add_scene(self.project_id, 1, "Opening", "Wide establishing shot")
        self.workspace.register_scene_asset(self.project_id, 1, "image", "assets/scene-1.png")
        self.workspace.set_references(
            self.project_id,
            [{"name": "Hero", "description": "Main character"}],
            [{"name": "City", "description": "Night city"}],
        )
        self.workspace.set_edit_plan(self.project_id, [1], notes="Open on the city")
        loaded = self.workspace.get_project(self.project_id)
        self.assertEqual(loaded["references"]["characters"][0]["name"], "Hero")
        self.assertEqual(loaded["edit_plan"]["sequence"], [1])


    def test_rejects_windows_drive_asset_paths_in_references(self):
        for unsafe_path in ("C:/outside.png", "D:\\outside.png"):
            with self.subTest(path=unsafe_path):
                def mutate(data):
                    data["references"]["characters"] = [{
                        "name": "Hero", "description": "A hero",
                        "reference_prompt": None, "asset_path": unsafe_path,
                    }]
                self.corrupt_and_assert_rejected(mutate)

    def test_rejects_windows_drive_asset_paths_in_scenes(self):
        self.workspace.add_scene(self.project_id, 1, "Purpose", "Description")
        self.workspace.register_scene_asset(self.project_id, 1, "image", "assets/frame.png")
        self.corrupt_and_assert_rejected(
            lambda data: data["scenes"][0]["assets"][0].update(path="C:/outside.png")
        )

    def test_rejects_single_backslash_asset_paths(self):
        def mutate(data):
            data["references"]["locations"] = [{
                "name": "City", "description": "A city",
                "reference_prompt": None, "asset_path": "assets\\outside.png",
            }]
        self.corrupt_and_assert_rejected(mutate)


if __name__ == "__main__":
    unittest.main()
