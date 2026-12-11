import json
import shutil
import threading
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = BASE_DIR / "config"
LOGS_DIR = BASE_DIR / "logs"
BACKUPS_DIR = BASE_DIR / "backups"
PERMISSIONS_FILE = CONFIG_DIR / "permissions.json"
AUDIT_LOG_FILE = LOGS_DIR / "audit.log"
ERROR_LOG_FILE = LOGS_DIR / "error.log"

VALID_CAPABILITIES = {
    "camera_access",
    "microphone_access",
    "screen_capture",
    "mouse_control",
    "keyboard_control",
    "code_modification",
    "internet_research",
}

SENSITIVE_CAPABILITIES = {
    "camera_access",
    "microphone_access",
    "screen_capture",
    "mouse_control",
    "keyboard_control",
    "code_modification",
}

DEFAULT_PERMISSIONS = {
    "camera_access": False,
    "microphone_access": False,
    "screen_capture": False,
    "mouse_control": False,
    "keyboard_control": False,
    "code_modification": False,
    "internet_research": True,
}


class PermissionDeniedError(PermissionError):
    """Raised when an action or sensor is attempted without explicit user approval."""


class PermissionGate:
    """Centralized permission, recording state, backup, and audit controller."""

    def __init__(self, base_dir: Path | None = None) -> None:
        root = Path(base_dir) if base_dir else BASE_DIR
        self.base_dir = root
        self.config_dir = root / "config"
        self.logs_dir = root / "logs"
        self.backups_dir = root / "backups"
        self.permissions_path = self.config_dir / "permissions.json"
        self.audit_log_path = self.logs_dir / "audit.log"
        self.error_log_path = self.logs_dir / "error.log"
        self._lock = threading.Lock()
        self._active_sensors: dict[str, bool] = {
            "camera": False,
            "microphone": False,
            "screen": False,
        }
        self._ensure_files()
        self._state = self._load_permissions()

    def _ensure_files(self) -> None:
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.backups_dir.mkdir(parents=True, exist_ok=True)
        if not self.permissions_path.exists():
            self.permissions_path.write_text(
                json.dumps(DEFAULT_PERMISSIONS, indent=2),
                encoding="utf-8",
            )
        if not self.audit_log_path.exists():
            self.audit_log_path.write_text("", encoding="utf-8")
        if not self.error_log_path.exists():
            self.error_log_path.write_text("", encoding="utf-8")

    def _load_permissions(self) -> dict[str, bool]:
        data = dict(DEFAULT_PERMISSIONS)
        try:
            loaded = json.loads(self.permissions_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                for key in VALID_CAPABILITIES:
                    if key in loaded:
                        data[key] = bool(loaded[key])
        except Exception as exc:
            self.log_error(f"Failed to load permissions.json: {exc}")
        return data

    def _persist_permissions(self) -> None:
        self.permissions_path.write_text(
            json.dumps(self._state, indent=2),
            encoding="utf-8",
        )

    def log_audit(self, event: str, actor: str = "system") -> None:
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{stamp}] [{actor}] {event}\n"
        with self._lock:
            with self.audit_log_path.open("a", encoding="utf-8") as fh:
                fh.write(line)

    def log_error(self, message: str, context: str = "permission_gate") -> None:
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{stamp}] [{context}] ERROR: {message}\n"
        with self._lock:
            with self.error_log_path.open("a", encoding="utf-8") as fh:
                fh.write(line)

    def set_permission(self, capability: str, granted: bool, reason: str = "explicit_user_decision") -> bool:
        if capability not in VALID_CAPABILITIES:
            raise ValueError(f"Unknown capability: {capability}")
        with self._lock:
            self._state[capability] = bool(granted)
            self._persist_permissions()
            if not granted:
                if capability == "camera_access":
                    self._active_sensors["camera"] = False
                elif capability == "microphone_access":
                    self._active_sensors["microphone"] = False
                elif capability == "screen_capture":
                    self._active_sensors["screen"] = False
        self.log_audit(
            f"Permission '{capability}' set to {bool(granted)} (reason={reason})",
            actor="user",
        )
        return bool(granted)

    def is_granted(self, capability: str) -> bool:
        if capability not in VALID_CAPABILITIES:
            return False
        with self._lock:
            return bool(self._state.get(capability, False))

    def require_permission(self, capability: str, action_detail: str = "") -> None:
        if capability not in VALID_CAPABILITIES:
            raise ValueError(f"Unknown capability: {capability}")
        if not self.is_granted(capability):
            msg = f"Blocked '{capability}' ({action_detail or 'no detail'}): explicit user permission not granted."
            self.log_error(msg, context="permission_gate")
            raise PermissionDeniedError(msg)
        self.log_audit(f"Authorized '{capability}': {action_detail or 'action'}")

    def set_recording_indicator(self, sensor: str, active: bool) -> dict[str, bool]:
        if sensor not in self._active_sensors:
            raise ValueError(f"Unknown sensor: {sensor}")
        cap_map = {
            "camera": "camera_access",
            "microphone": "microphone_access",
            "screen": "screen_capture",
        }
        if active:
            self.require_permission(cap_map[sensor], f"start_{sensor}_recording")
        with self._lock:
            self._active_sensors[sensor] = bool(active)
        self.log_audit(f"Sensor '{sensor}' active/recording state -> {bool(active)}")
        return self.get_recording_status()

    def get_recording_status(self) -> dict[str, bool]:
        with self._lock:
            status = dict(self._active_sensors)
            status["any_recording_or_active"] = any(self._active_sensors.values())
            return status

    def create_backup(self, tag: str = "gate_snapshot") -> Path:
        safe_tag = "".join(ch if ch.isalnum() or ch in {"_", "-"} else "_" for ch in tag)[:40] or "snapshot"
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        dest = self.backups_dir / f"{safe_tag}_{stamp}"
        dest.mkdir(parents=True, exist_ok=True)
        skip = {"venv", "backups", ".git", "__pycache__"}
        for item in self.base_dir.iterdir():
            if item.name in skip:
                continue
            target = dest / item.name
            if item.is_dir():
                shutil.copytree(item, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            else:
                shutil.copy2(item, target)
        self.log_audit(f"Created backup at {dest}")
        return dest

    def snapshot(self) -> dict:
        with self._lock:
            perms = dict(self._state)
            sensors = dict(self._active_sensors)
        return {
            "permissions": perms,
            "sensors": sensors,
            "any_recording_or_active": any(sensors.values()),
        }
