import tempfile
import tkinter as tk
import unittest
from pathlib import Path

from app.companion_core import CompanionCoreEngine
from app.knowledge.learning_engine import ContinuousLearningEngine
from app.security.permission_gate import PermissionGate
from app.ui.second_agent_dashboard import SecondAgentDashboard


class TestSecondAgentDashboard(unittest.TestCase):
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
        self.ui = SecondAgentDashboard(root=self.tk_root, gate=self.gate, learner=self.learner, core=self.core)

    def tearDown(self) -> None:
        if hasattr(self, "tk_root"):
            try:
                self.tk_root.destroy()
            except Exception:
                pass
        self._tmp.cleanup()

    def test_sensors_off_by_default_and_emergency_stop(self) -> None:
        self.assertFalse(self.ui.var_cam.get())
        self.assertFalse(self.ui.var_mic.get())
        self.assertFalse(self.ui.var_scr.get())
        self.ui.toggle_perm("camera_access", True)
        self.assertTrue(self.ui.var_cam.get())
        self.ui.emergency_stop()
        self.assertFalse(self.ui.var_cam.get())
        self.assertIn("SAFE: SENSORS OFF", self.ui.lbl_sensor_status.cget("text"))
        self.assertTrue(self.ui._stop_requested)

    def test_navigation_and_approval_flow(self) -> None:
        self.ui.select_nav("permissions")
        self.assertEqual(self.ui.active_nav, "permissions")
        self.ui.deny_action()
        self.assertIsNone(self.ui.pending_approval)


if __name__ == "__main__":
    unittest.main()
