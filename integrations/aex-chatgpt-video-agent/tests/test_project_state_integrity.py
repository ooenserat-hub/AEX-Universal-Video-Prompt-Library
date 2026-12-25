"""Project JSON integrity and approval invariant regression tests."""
import json
import tempfile
import unittest
from pathlib import Path

from aex_bridge.production import InvalidProjectData, ProductionWorkspace


class ProjectStateIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.workspace = ProductionWorkspace(Path(self.temp.name) / "workspace")
        self.project = self.workspace.create_project("Integrity fixture")
        self.project_id = self.project["project_id"]
        self.path = self.workspace.root / f"{self.project_id}.json"

    def add_prompted_scene(self, number):
        self.workspace.add_scene(self.project_id, number, f"Scene {number}", "Fixture description")
        self.workspace.save_scene_prompts(
            self.project_id, number, f"Image prompt {number}", f"Video prompt {number}"
        )

    def test_malformed_json_is_reported_as_invalid_project_data(self):
        self.path.write_text("{broken", encoding="utf-8")
        with self.assertRaises(InvalidProjectData):
            self.workspace.get_project(self.project_id)

    def test_non_object_json_is_rejected(self):
        self.path.write_text(json.dumps(["not", "a", "project"]), encoding="utf-8")
        with self.assertRaises(InvalidProjectData):
            self.workspace.get_project(self.project_id)

    def test_invalid_status_and_approval_shapes_are_rejected(self):
        for mutate in (
            lambda data: data.update(status="completed_without_definition"),
            lambda data: data.update(approval={"generation": "yes", "publishing": False}),
            lambda data: data.update(approval={"generation": False, "publishing": True}),
        ):
            with self.subTest(mutate=mutate):
                data = self.workspace.create_project("Fresh fixture")
                record = self.workspace.get_project(data["project_id"])
                mutate(record)
                (self.workspace.root / f"{data['project_id']}.json").write_text(
                    json.dumps(record), encoding="utf-8"
                )
                with self.assertRaises(InvalidProjectData):
                    self.workspace.get_project(data["project_id"])

    def test_duplicate_scene_numbers_are_rejected_on_read(self):
        self.add_prompted_scene(1)
        record = self.workspace.get_project(self.project_id)
        record["scenes"].append(dict(record["scenes"][0]))
        self.path.write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaises(InvalidProjectData):
            self.workspace.get_project(self.project_id)

    def test_prompt_edit_revokes_approval_and_normalizes_all_scene_states(self):
        self.add_prompted_scene(1)
        self.add_prompted_scene(2)
        self.workspace.mark_awaiting_approval(self.project_id)
        self.workspace.approve_generation(self.project_id, "APPROVE GENERATION")
        self.workspace.record_scene_status(self.project_id, 1, "blocked", "Fixture hold")
        updated = self.workspace.save_scene_prompts(
            self.project_id, 1, "Revised image prompt", "Revised video prompt"
        )
        self.assertEqual(updated["status"], "in_production")
        self.assertFalse(updated["approval"]["generation"])
        self.assertEqual(
            [scene["status"] for scene in updated["scenes"]],
            ["prompts_ready", "prompts_ready"],
        )
        self.assertTrue(all("status_note" not in scene for scene in updated["scenes"]))

    def approve_single_scene_project(self):
        self.add_prompted_scene(1)
        self.workspace.mark_awaiting_approval(self.project_id)
        self.workspace.approve_generation(self.project_id, "APPROVE GENERATION")

    def assert_approval_revoked(self):
        updated = self.workspace.get_project(self.project_id)
        self.assertFalse(updated["approval"]["generation"])
        self.assertEqual(updated["status"], "in_production")
        self.assertEqual(updated["scenes"][0]["status"], "prompts_ready")
        self.assertNotIn("status_note", updated["scenes"][0])

    def test_production_input_edits_revoke_existing_generation_approval(self):
        mutations = (
            lambda: self.workspace.update_brief(self.project_id, logline="Revised premise"),
            lambda: self.workspace.save_story(self.project_id, "Revised outline", "Revised script"),
            lambda: self.workspace.set_references(
                self.project_id,
                [{"name": "Hero", "description": "Revised character"}],
                [{"name": "City", "description": "Revised location"}],
            ),
            lambda: self.workspace.update_production_settings(
                self.project_id, visual_style="Revised visual style"
            ),
            lambda: self.workspace.register_scene_asset(
                self.project_id, 1, "image", "assets/revised-reference.png"
            ),
            lambda: self.workspace.set_edit_plan(
                self.project_id, [1], notes="Revised edit plan"
            ),
        )
        for mutate in mutations:
            with self.subTest(mutation=mutate):
                self.approve_single_scene_project()
                self.workspace.record_scene_status(
                    self.project_id, 1, "blocked", "Old approval state"
                )
                mutate()
                self.assert_approval_revoked()
                self.project = self.workspace.create_project("Next fixture")
                self.project_id = self.project["project_id"]
                self.path = self.workspace.root / f"{self.project_id}.json"

    def test_empty_brief_and_settings_updates_preserve_existing_approval(self):
        self.approve_single_scene_project()
        self.workspace.update_brief(self.project_id)
        self.workspace.update_production_settings(self.project_id)
        updated = self.workspace.get_project(self.project_id)
        self.assertTrue(updated["approval"]["generation"])
        self.assertEqual(updated["status"], "approved_for_generation")

    def test_adding_scene_after_approval_revokes_approval_for_all_scenes(self):
        self.approve_single_scene_project()
        self.workspace.add_scene(
            self.project_id, 2, "New scene", "New production content"
        )
        updated = self.workspace.get_project(self.project_id)
        self.assertFalse(updated["approval"]["generation"])
        self.assertEqual(updated["status"], "in_production")
        self.assertEqual(
            [scene["status"] for scene in updated["scenes"]],
            ["prompts_ready", "planned"],
        )

    def test_excessively_nested_json_is_reported_as_invalid_project_data(self):
        self.path.write_text("[" * 2000 + "0" + "]" * 2000, encoding="utf-8")
        with self.assertRaises(InvalidProjectData):
            self.workspace.get_project(self.project_id)

    def test_non_object_json_is_rejected(self):
        self.path.write_text(json.dumps(["not", "a", "project"]), encoding="utf-8")
        with self.assertRaises(InvalidProjectData):
            self.workspace.get_project(self.project_id)

    def test_invalid_status_and_approval_shapes_are_rejected(self):
        for mutate in (
            lambda data: data.update(status="completed_without_definition"),
            lambda data: data.update(approval={"generation": "yes", "publishing": False}),
            lambda data: data.update(approval={"generation": False, "publishing": True}),
        ):
            with self.subTest(mutate=mutate):
                data = self.workspace.create_project("Fresh fixture")
                record = self.workspace.get_project(data["project_id"])
                mutate(record)
                (self.workspace.root / f"{data['project_id']}.json").write_text(
                    json.dumps(record), encoding="utf-8"
                )
                with self.assertRaises(InvalidProjectData):
                    self.workspace.get_project(data["project_id"])

    def test_duplicate_scene_numbers_are_rejected_on_read(self):
        self.add_prompted_scene(1)
        record = self.workspace.get_project(self.project_id)
        record["scenes"].append(dict(record["scenes"][0]))
        self.path.write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaises(InvalidProjectData):
            self.workspace.get_project(self.project_id)

    def test_prompt_edit_revokes_approval_and_normalizes_all_scene_states(self):
        self.add_prompted_scene(1)
        self.add_prompted_scene(2)
        self.workspace.mark_awaiting_approval(self.project_id)
        self.workspace.approve_generation(self.project_id, "APPROVE GENERATION")
        self.workspace.record_scene_status(self.project_id, 1, "blocked", "Fixture hold")
        updated = self.workspace.save_scene_prompts(
            self.project_id, 1, "Revised image prompt", "Revised video prompt"
        )
        self.assertEqual(updated["status"], "in_production")
        self.assertFalse(updated["approval"]["generation"])
        self.assertEqual(
            [scene["status"] for scene in updated["scenes"]],
            ["prompts_ready", "prompts_ready"],
        )
        self.assertTrue(all("status_note" not in scene for scene in updated["scenes"]))

    def test_generation_approval_flag_cannot_authorize_nonapproved_project(self):
        self.add_prompted_scene(1)
        record = self.workspace.get_project(self.project_id)
        record["approval"]["generation"] = True
        self.path.write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaises(InvalidProjectData):
            self.workspace.get_project(self.project_id)

    def test_awaiting_approval_requires_at_least_one_scene(self):
        record = self.workspace.get_project(self.project_id)
        record["status"] = "awaiting_approval"
        self.path.write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaises(InvalidProjectData):
            self.workspace.get_project(self.project_id)

    def test_approved_project_requires_every_scene_to_be_approved(self):
        self.add_prompted_scene(1)
        self.workspace.mark_awaiting_approval(self.project_id)
        self.workspace.approve_generation(self.project_id, "APPROVE GENERATION")
        record = self.workspace.get_project(self.project_id)
        record["scenes"][0]["status"] = "planned"
        self.path.write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaises(InvalidProjectData):
            self.workspace.get_project(self.project_id)

    def test_scene_approval_gate_states_require_project_level_workflow(self):
        self.add_prompted_scene(1)
        for status in ("awaiting_approval", "approved_for_generation"):
            with self.subTest(status=status):
                with self.assertRaises(InvalidProjectData):
                    self.workspace.record_scene_status(
                        self.project_id, 1, status
                    )

    def test_approved_project_requires_generation_approval_flag(self):
        self.add_prompted_scene(1)
        self.workspace.mark_awaiting_approval(self.project_id)
        self.workspace.approve_generation(self.project_id, "APPROVE GENERATION")
        record = self.workspace.get_project(self.project_id)
        record["approval"]["generation"] = False
        self.path.write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaises(InvalidProjectData):
            self.workspace.get_project(self.project_id)


if __name__ == "__main__":
    unittest.main()
