import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.knowledge.learning_engine import ContinuousLearningEngine
from app.security.permission_gate import PermissionGate
from app.ui.companion_window import PersonalCompanionUI
from app.vision.companion_vision import CompanionVisionController


class TestDashboardWiring(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._tmp.name)
        self.gate = PermissionGate(base_dir=self.root_dir)
        self.learner = ContinuousLearningEngine(base_dir=self.root_dir)
        self.vision = CompanionVisionController(
            permission_gate=self.gate,
            captures_dir=self.root_dir / "captures",
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_dashboard_wires_gate_learner_and_vision(self) -> None:
        try:
            import tkinter as tk
            root = tk.Tk()
            root.withdraw()
        except tk.TclError:
            self.skipTest("Tkinter display not available in this environment")

        try:
            with patch("app.ui.companion_window.get_system_metrics", return_value={"cpu_pct": 5.0, "ram_pct": 30.0, "disk_pct": 40.0}), \
                 patch("app.ui.companion_window.check_internet_online", return_value=False):
                app = PersonalCompanionUI(root=root, gate=self.gate, learner=self.learner, vision=self.vision)
                self.assertIn("OFF", app.lbl_rec_badge.cget("text"))

                # Denied without permission
                app.set_sensor_permission("screen_capture", False)
                self.assertFalse(app.gate.is_granted("screen_capture"))

                # Granted and stopped cleanly
                app.set_sensor_permission("screen_capture", True)
                self.assertTrue(app.gate.is_granted("screen_capture"))
                app.stop_recording_all()
                self.assertFalse(app.vision.get_vision_indicator()["any_active"])

                # Learning flow wired
                app.entry_chat.insert(0, "Test Lecture | Python modules and tests")
                res = app.learn_action(use_llm=False)
                self.assertIsNotNone(res)
                self.assertGreater(res["note_id"], 0)
        finally:
            try:
                root.destroy()
            except Exception:
                pass


if __name__ == "__main__":
    unittest.main()
