import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.computer_tasks.companion_actions import CompanionComputerActions
from app.knowledge.learning_engine import ContinuousLearningEngine
from app.security.permission_gate import PermissionDeniedError, PermissionGate
from app.ui.companion_window import PersonalCompanionUI
from app.vision.companion_vision import ApprovalRequiredError, CompanionVisionController


class TestCompanionUIAndActions(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._tmp.name)
        (self.root_dir / "sample_notes.txt").write_text("companion test note", encoding="utf-8")
        self.gate = PermissionGate(base_dir=self.root_dir)
        self.learner = ContinuousLearningEngine(base_dir=self.root_dir)
        self.vision = CompanionVisionController(permission_gate=self.gate, captures_dir=self.root_dir / "cap")
        self.actions = CompanionComputerActions(base_dir=self.root_dir, gate=self.gate, vision=self.vision)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_computer_actions_require_approval(self) -> None:
        hits = self.actions.search_files("sample_notes")
        self.assertIn("sample_notes.txt", hits)

        with self.assertRaises(ApprovalRequiredError):
            self.actions.launch_approved_app("notepad", approved=False, reason="test")
        with self.assertRaises(PermissionDeniedError):
            self.actions.click_approved(50, 50, approved=True, reason="test")

    def test_companion_ui_states_and_stop(self) -> None:
        try:
            import tkinter as tk
            root = tk.Tk()
            root.withdraw()
        except tk.TclError:
            self.skipTest("Tkinter display unavailable")

        try:
            with patch("app.ui.companion_window.get_system_metrics", return_value={"cpu_pct": 12.0, "ram_pct": 40.0, "disk_pct": 50.0}), \
                 patch("app.ui.companion_window.check_internet_online", return_value=False):
                ui = PersonalCompanionUI(root=root, gate=self.gate, learner=self.learner, vision=self.vision, actions=self.actions)
                self.assertEqual(ui.avatar_state, "Idle")
                ui.set_avatar_state("Speaking")
                self.assertEqual(ui.avatar_state, "Speaking")

                ui.set_sensor_permission("microphone_access", True)
                self.assertIn("MIC ON", ui.lbl_rec_badge.cget("text"))
                ui.stop_recording_all()
                self.assertIn("SAFE", ui.lbl_rec_badge.cget("text"))
                self.assertEqual(ui.avatar_state, "Idle")
        finally:
            try:
                root.destroy()
            except Exception:
                pass


if __name__ == "__main__":
    unittest.main()
