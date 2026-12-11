import tempfile
import tkinter as tk
import unittest
from pathlib import Path

from app.companion_core import CompanionCoreEngine
from app.knowledge.learning_engine import ContinuousLearningEngine
from app.security.permission_gate import PermissionGate
from app.ui.studio_companion import StudioCompanionDashboard


class TestStudioUISync(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._tmp.name)
        self.gate = PermissionGate(base_dir=self.root_dir)
        self.learner = ContinuousLearningEngine(base_dir=self.root_dir)
        self.core = CompanionCoreEngine(base_dir=self.root_dir, gate=self.gate, learner=self.learner)
        try:
            self.tk_root = tk.Tk()
        except tk.TclError:
            self.skipTest("Tkinter display unavailable in headless test runner.")
        self.ui = StudioCompanionDashboard(root=self.tk_root, gate=self.gate, learner=self.learner, core=self.core)

    def tearDown(self) -> None:
        if hasattr(self, "tk_root"):
            try:
                self.tk_root.destroy()
            except Exception:
                pass
        self._tmp.cleanup()

    def test_sensors_off_and_emergency_stop_syncs_checkboxes(self) -> None:
        self.assertFalse(self.ui.var_cam.get())
        self.assertFalse(self.ui.var_mic.get())
        self.assertFalse(self.ui.var_scr.get())
        self.ui.toggle_perm("microphone_access", True)
        self.assertTrue(self.ui.var_mic.get())
        self.ui.emergency_stop()
        self.assertFalse(self.ui.var_mic.get())
        self.assertIn("SAFE: SENSORS OFF", self.ui.lbl_sensor_status.cget("text"))
        self.assertTrue(self.ui._stop_requested)

    def test_navigation_mood_and_deny_approval(self) -> None:
        self.ui.select_nav("settings")
        self.assertEqual(self.ui.active_nav, "settings")
        self.ui.set_mood_and_state("Focused", "Thinking")
        self.assertEqual(self.ui.mood, "Focused")
        self.assertEqual(self.ui.avatar_state, "Thinking")
        self.ui.deny_action()
        self.assertIsNone(self.ui.pending_approval)

    def test_emergency_stop_blocks_inflight_reply_completion(self) -> None:
        self.ui.var_speak.set(True)
        self.ui.set_mood_and_state("Focused", "Speaking")
        self.ui.emergency_stop()
        self.ui._finish_reply("test prompt", "test response")
        self.assertEqual(self.ui.avatar_state, "Idle")
        self.assertIsNone(self.ui._tts_proc)


if __name__ == "__main__":
    unittest.main()
