import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.security.permission_gate import PermissionDeniedError, PermissionGate
from app.vision.companion_vision import ApprovalRequiredError, CompanionVisionController


class TestCompanionVision(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.gate = PermissionGate(base_dir=self.root)
        self.vision = CompanionVisionController(
            permission_gate=self.gate,
            captures_dir=self.root / "captures",
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_vision_and_input_off_by_default(self) -> None:
        ind = self.vision.get_vision_indicator()
        self.assertFalse(ind["any_active"])
        self.assertEqual(ind["indicator_label"], "OFF (Safe)")

        with self.assertRaises(PermissionDeniedError):
            self.vision.start_screen_sharing()
        with self.assertRaises(PermissionDeniedError):
            self.vision.start_camera()
        with self.assertRaises(PermissionDeniedError):
            self.vision.perform_approved_mouse_click(10, 20, approved=True, reason="test")
        with self.assertRaises(PermissionDeniedError):
            self.vision.perform_approved_keyboard_type("hi", approved=True, reason="test")

    def test_indicator_and_immediate_stop(self) -> None:
        self.gate.set_permission("screen_capture", True, "test")
        self.gate.set_permission("camera_access", True, "test")

        self.vision.start_screen_sharing()
        self.vision.start_camera()
        ind = self.vision.get_vision_indicator()
        self.assertTrue(ind["screen_active"])
        self.assertTrue(ind["camera_active"])
        self.assertTrue(ind["any_active"])
        self.assertIn("ACTIVE", ind["indicator_label"])

        stopped = self.vision.stop_all_vision()
        self.assertFalse(stopped["any_active"])
        self.assertEqual(stopped["indicator_label"], "OFF (Safe)")

    def test_mouse_and_keyboard_require_explicit_approval(self) -> None:
        self.gate.set_permission("mouse_control", True, "test")
        self.gate.set_permission("keyboard_control", True, "test")

        with self.assertRaises(ApprovalRequiredError):
            self.vision.perform_approved_mouse_click(100, 100, approved=False, reason="unapproved")
        with self.assertRaises(ApprovalRequiredError):
            self.vision.perform_approved_keyboard_type("abc", approved=False, reason="unapproved")

        with patch("app.vision.companion_vision.ctypes", None):
            res_m = self.vision.perform_approved_mouse_click(120, 240, approved=True, reason="user approved test")
            res_k = self.vision.perform_approved_keyboard_type("hello", approved=True, reason="user approved test")
        self.assertEqual(res_m["status"], "executed")
        self.assertEqual(res_k["status"], "executed")


if __name__ == "__main__":
    unittest.main()
