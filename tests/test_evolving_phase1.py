import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from app.evolving_agent.phase1_core import Phase1EvolvingCore
from app.security.permission_gate import PermissionGate
from app.ui.evolving_chat_dashboard import Phase1ChatDashboard


class TestEvolvingPhase1(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._tmp.name)
        self.gate = PermissionGate(base_dir=self.root_dir)
        self.core = Phase1EvolvingCore(base_dir=self.root_dir, gate=self.gate)
        try:
            self.tk_root = tk.Tk()
        except tk.TclError:
            self.skipTest("Tkinter display unavailable in headless test runner.")
        self.ui = Phase1ChatDashboard(root=self.tk_root, core=self.core, gate=self.gate)

    def tearDown(self) -> None:
        if hasattr(self, "tk_root"):
            try:
                self.tk_root.destroy()
            except Exception:
                pass
        self._tmp.cleanup()

    def _perm_enabled(self, cap: str) -> bool:
        for attr in ("permissions", "state", "_state"):
            obj = getattr(self.gate, attr, None)
            if isinstance(obj, dict):
                perms = obj.get("permissions", obj)
                if isinstance(perms, dict) and cap in perms:
                    return bool(perms[cap])
        return False

    def test_phase1_memory_history_and_clear(self) -> None:
        self.ui.entry_mem.insert(0, "Prefers local Python scripts")
        self.ui.save_memory()
        self.assertIn("Prefers local Python scripts", self.core.get_memories())

        self.core.append_message("user", "Hello Phase 1")
        self.core.append_message("assistant", "Hi there")
        self.ui._render_history()
        self.assertEqual(len(self.core.get_messages()), 2)

        self.ui.clear_conversation()
        self.assertEqual(self.core.get_messages(), [])

    def test_sensors_off_and_stop_controls(self) -> None:
        self.assertFalse(self._perm_enabled("camera_access"))
        self.assertFalse(self._perm_enabled("microphone_access"))
        self.assertFalse(self._perm_enabled("screen_capture"))

        with patch("app.evolving_agent.phase1_core.ask_local_llama", return_value="Mocked local reply"):
            self.ui._stop_generation = True
            self.ui._is_generating = True
            self.ui._on_reply("Should be ignored after stop")
            self.assertEqual(self.core.get_messages(), [])

        self.ui.emergency_stop()
        self.assertFalse(self._perm_enabled("camera_access"))
        self.assertFalse(self._perm_enabled("microphone_access"))
        self.assertFalse(self._perm_enabled("screen_capture"))


if __name__ == "__main__":
    unittest.main()
