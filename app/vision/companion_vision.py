from __future__ import annotations

import ctypes
from datetime import datetime
from pathlib import Path
from typing import Any

from app.security.permission_gate import PermissionDeniedError, PermissionGate

BASE_DIR = Path(__file__).resolve().parent.parent
CAPTURES_DIR = BASE_DIR / "uploads" / "vision_captures"


class ApprovalRequiredError(PermissionDeniedError):
    """Raised when a mouse, keyboard, or other action lacks explicit per-action approval."""


class CompanionVisionController:
    """Permission-gated screen capture, camera preview, and approved input controller."""

    def __init__(self, permission_gate: PermissionGate | None = None, captures_dir: Path | None = None) -> None:
        self.gate = permission_gate or PermissionGate(base_dir=BASE_DIR)
        self.captures_dir = Path(captures_dir) if captures_dir else CAPTURES_DIR
        self.captures_dir.mkdir(parents=True, exist_ok=True)
        self._screen_active = False
        self._camera_active = False
        self._last_capture_path: str | None = None

    def get_vision_indicator(self) -> dict[str, Any]:
        """Returns a clear, persistent indicator state for UI and status bars."""
        screen_on = bool(self._screen_active and self.gate.is_granted("screen_capture"))
        camera_on = bool(self._camera_active and self.gate.is_granted("camera_access"))
        if not screen_on and self._screen_active:
            self._screen_active = False
        if not camera_on and self._camera_active:
            self._camera_active = False
        any_on = screen_on or camera_on
        label = "OFF (Safe)"
        if screen_on and camera_on:
            label = "ACTIVE: SCREEN + CAMERA ON"
        elif screen_on:
            label = "ACTIVE: SCREEN SHARING ON"
        elif camera_on:
            label = "ACTIVE: CAMERA VISION ON"
        return {
            "screen_active": screen_on,
            "camera_active": camera_on,
            "any_active": any_on,
            "indicator_label": label,
            "last_capture": self._last_capture_path,
        }

    def start_screen_sharing(self) -> dict[str, Any]:
        self.gate.require_permission("screen_capture", "start_screen_sharing")
        self.gate.set_recording_indicator("screen", True)
        self._screen_active = True
        self.gate.log_audit("Screen sharing started by user permission", actor="user")
        return self.get_vision_indicator()

    def stop_screen_sharing(self) -> dict[str, Any]:
        self._screen_active = False
        if self.gate.get_recording_status().get("screen"):
            self.gate.set_recording_indicator("screen", False)
        self.gate.log_audit("Screen sharing stopped", actor="user")
        return self.get_vision_indicator()

    def start_camera(self) -> dict[str, Any]:
        self.gate.require_permission("camera_access", "start_camera_vision")
        self.gate.set_recording_indicator("camera", True)
        self._camera_active = True
        self.gate.log_audit("Camera vision started by user permission", actor="user")
        return self.get_vision_indicator()

    def stop_camera(self) -> dict[str, Any]:
        self._camera_active = False
        if self.gate.get_recording_status().get("camera"):
            self.gate.set_recording_indicator("camera", False)
        self.gate.log_audit("Camera vision stopped", actor="user")
        return self.get_vision_indicator()

    def stop_all_vision(self) -> dict[str, Any]:
        """Immediate emergency/user stop for both screen capture and camera vision."""
        self._screen_active = False
        self._camera_active = False
        for sensor in ("screen", "camera"):
            if self.gate.get_recording_status().get(sensor):
                self.gate.set_recording_indicator(sensor, False)
        self.gate.log_audit("Immediate stop_all_vision triggered", actor="user")
        return self.get_vision_indicator()

    def capture_screen_snapshot(self, monitor_index: int = 1) -> dict[str, Any]:
        self.gate.require_permission("screen_capture", "capture_screen_snapshot")
        try:
            import mss  # type: ignore
            from PIL import Image  # type: ignore
        except ImportError as exc:
            self.gate.log_error(f"Screen capture dependency missing: {exc}", context="companion_vision")
            raise RuntimeError("Screen capture requires 'mss' and 'pillow' in venv.") from exc

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        out_path = self.captures_dir / f"screen_{stamp}.png"
        with mss.mss() as sct:
            monitors = sct.monitors
            idx = monitor_index if 0 <= monitor_index < len(monitors) else 1
            shot = sct.grab(monitors[idx])
            img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
            img.save(out_path)

        self._last_capture_path = str(out_path)
        self.gate.log_audit(f"Captured screen snapshot: {out_path.name}", actor="user")
        return {
            "path": str(out_path),
            "width": shot.width,
            "height": shot.height,
            "indicator": self.get_vision_indicator(),
        }

    def capture_camera_frame(self, device_index: int = 0) -> dict[str, Any]:
        self.gate.require_permission("camera_access", "capture_camera_frame")
        try:
            import cv2  # type: ignore
        except ImportError as exc:
            self.gate.log_error(f"Camera dependency missing: {exc}", context="companion_vision")
            raise RuntimeError("Camera vision requires 'opencv-python' in venv.") from exc

        cap = cv2.VideoCapture(device_index)
        try:
            if not cap.isOpened():
                raise RuntimeError(f"Unable to open camera device {device_index}.")
            ok, frame = cap.read()
            if not ok or frame is None:
                raise RuntimeError(f"Failed to read frame from camera device {device_index}.")
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            out_path = self.captures_dir / f"camera_{stamp}.png"
            cv2.imwrite(str(out_path), frame)
            h, w = frame.shape[:2]
        finally:
            cap.release()

        self._last_capture_path = str(out_path)
        self.gate.log_audit(f"Captured camera frame: {out_path.name}", actor="user")
        return {
            "path": str(out_path),
            "width": int(w),
            "height": int(h),
            "indicator": self.get_vision_indicator(),
        }

    def analyze_image(self, image_path: Path) -> dict[str, Any]:
        """Lightweight local image inspection without external paid APIs."""
        p = Path(image_path)
        if not p.exists() or not p.is_file():
            raise FileNotFoundError(f"Image not found: {p}")
        try:
            from PIL import Image, ImageStat  # type: ignore
        except ImportError as exc:
            raise RuntimeError("Image analysis requires 'pillow' in venv.") from exc

        with Image.open(p) as im:
            rgb = im.convert("RGB")
            w, h = rgb.size
            stat = ImageStat.Stat(rgb)
            mean_rgb = [round(v, 1) for v in stat.mean[:3]]
        brightness = round(sum(mean_rgb) / 3.0, 1)
        return {
            "file": p.name,
            "width": w,
            "height": h,
            "mean_rgb": mean_rgb,
            "brightness": brightness,
            "summary": f"Image '{p.name}' ({w}x{h}), mean brightness {brightness}/255.",
        }

    def perform_approved_mouse_click(self, x: int, y: int, approved: bool = False, reason: str = "") -> dict[str, Any]:
        self.gate.require_permission("mouse_control", f"mouse_click({x},{y})")
        if not approved:
            msg = f"Mouse click at ({x}, {y}) blocked: explicit per-action approval not provided."
            self.gate.log_error(msg, context="companion_vision")
            raise ApprovalRequiredError(msg)
        if reason.strip() == "":
            raise ValueError("A clear reason is required for any approved mouse action.")

        if hasattr(ctypes, "windll"):
            ctypes.windll.user32.SetCursorPos(int(x), int(y))
            # MOUSEEVENTF_LEFTDOWN = 0x0002, MOUSEEVENTF_LEFTUP = 0x0004
            ctypes.windll.user32.mouse_event(0x0002, 0, 0, 0, 0)
            ctypes.windll.user32.mouse_event(0x0004, 0, 0, 0, 0)

        self.gate.log_audit(f"Approved mouse click at ({x},{y}) - reason: {reason}", actor="user")
        return {"status": "executed", "action": "mouse_click", "x": int(x), "y": int(y), "reason": reason}

    def perform_approved_keyboard_type(self, text: str, approved: bool = False, reason: str = "") -> dict[str, Any]:
        self.gate.require_permission("keyboard_control", "keyboard_type")
        if not approved:
            msg = "Keyboard input blocked: explicit per-action approval not provided."
            self.gate.log_error(msg, context="companion_vision")
            raise ApprovalRequiredError(msg)
        if not text:
            raise ValueError("Text to type cannot be empty.")
        if reason.strip() == "":
            raise ValueError("A clear reason is required for any approved keyboard action.")

        if hasattr(ctypes, "windll"):
            # KEYEVENTF_UNICODE = 0x0004
            for ch in text:
                code = ord(ch)
                ctypes.windll.user32.keybd_event(0, 0, 0x0004, code)
                ctypes.windll.user32.keybd_event(0, 0, 0x0004 | 0x0002, code)

        self.gate.log_audit(f"Approved keyboard type ({len(text)} chars) - reason: {reason}", actor="user")
        return {"status": "executed", "action": "keyboard_type", "length": len(text), "reason": reason}
