import tempfile
import unittest
from pathlib import Path

from app.security.permission_gate import PermissionDeniedError, PermissionGate


class TestPermissionGate(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.gate = PermissionGate(base_dir=Path(self._tmp.name))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_sensitive_actions_denied_by_default(self) -> None:
        for cap in ("camera_access", "microphone_access", "screen_capture", "mouse_control", "keyboard_control", "code_modification"):
            self.assertFalse(self.gate.is_granted(cap))
            with self.assertRaises(PermissionDeniedError):
                self.gate.require_permission(cap, "unit test check")

    def test_permission_grant_and_recording_indicator(self) -> None:
        self.gate.set_permission("camera_access", True, "test_enable")
        self.assertTrue(self.gate.is_granted("camera_access"))
        status = self.gate.set_recording_indicator("camera", True)
        self.assertTrue(status["camera"])
        self.assertTrue(status["any_recording_or_active"])

        self.gate.set_permission("camera_access", False, "test_revoke")
        status_after = self.gate.get_recording_status()
        self.assertFalse(status_after["camera"])
        self.assertFalse(status_after["any_recording_or_active"])

    def test_backup_and_audit_log(self) -> None:
        (Path(self._tmp.name) / "sample.txt").write_text("hello", encoding="utf-8")
        bk = self.gate.create_backup("unit_test")
        self.assertTrue(bk.exists())
        self.assertTrue((bk / "sample.txt").exists())
        audit_content = self.gate.audit_log_path.read_text(encoding="utf-8")
        self.assertIn("Created backup at", audit_content)


if __name__ == "__main__":
    unittest.main()
