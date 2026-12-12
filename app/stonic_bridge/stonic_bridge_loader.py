from __future__ import annotations

import json
import tomllib
from pathlib import Path

BRIDGE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BRIDGE_DIR / "assets"
STONIC_VOICE_DIR = Path(r"E:\Personal-AI-Agent\stonic_recovery\Python_Files\stonic-voice")
PERMISSIONS_FILE = BRIDGE_DIR.parent / "config" / "permissions.json"

THEME_PRESETS = {
    "cyan": {
        "accent": "#38BDF8",
        "border": "#1D8FE1",
        "preview": str(ASSETS_DIR / "stonic-theme-cyan.png"),
    },
    "emerald": {
        "accent": "#34D399",
        "border": "#10B981",
        "preview": str(ASSETS_DIR / "stonic-theme-emerald.png"),
    },
    "crimson": {
        "accent": "#F87171",
        "border": "#EF4444",
        "preview": str(ASSETS_DIR / "stonic-theme-crimson.png"),
    },
}


def load_permissions_state() -> dict:
    defaults = {
        "camera_access": False,
        "microphone_access": False,
        "screen_capture": False,
        "mouse_control": False,
        "keyboard_control": False,
        "code_modification": False,
        "internet_research": True,
        "internet_enabled": True,
    }
    if PERMISSIONS_FILE.exists():
        try:
            loaded = json.loads(PERMISSIONS_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                defaults.update(loaded)
        except Exception:
            pass
    return defaults


def set_internet_enabled(enabled: bool) -> dict:
    perms = load_permissions_state()
    perms["internet_enabled"] = bool(enabled)
    perms["internet_research"] = bool(enabled)
    PERMISSIONS_FILE.parent.mkdir(parents=True, exist_ok=True)
    PERMISSIONS_FILE.write_text(json.dumps(perms, indent=2) + "\n", encoding="utf-8")
    return perms


def load_stonic_bridge_context() -> dict:
    perms = load_permissions_state()
    logo_transparent = ASSETS_DIR / "logo_withoutbackground.png"
    logo_fallback = ASSETS_DIR / "logo.png"

    context = {
        "bridge_dir": str(BRIDGE_DIR),
        "assets_dir": str(ASSETS_DIR),
        "stonic_voice_dir": str(STONIC_VOICE_DIR),
        "stonic_voice_available": STONIC_VOICE_DIR.exists(),
        "logo_path": str(logo_transparent) if logo_transparent.exists() else str(logo_fallback),
        "themes": THEME_PRESETS,
        "soul_text": "",
        "memory_text": "",
        "settings": {},
        "permissions": perms,
        "internet_enabled": bool(perms.get("internet_enabled", False)),
        "voice_enabled": bool(perms.get("microphone_access", False)),
        "screen_enabled": bool(perms.get("screen_capture", False)),
    }

    soul_file = BRIDGE_DIR / "STONIC_SOUL.md"
    mem_file = BRIDGE_DIR / "STONIC_MEMORY.md"
    cfg_file = BRIDGE_DIR / "stonic_settings.toml"

    if soul_file.exists():
        context["soul_text"] = soul_file.read_text(encoding="utf-8", errors="replace")
    if mem_file.exists():
        context["memory_text"] = mem_file.read_text(encoding="utf-8", errors="replace")
    if cfg_file.exists():
        try:
            with cfg_file.open("rb") as fh:
                context["settings"] = tomllib.load(fh)
        except Exception:
            context["settings"] = {}
    return context

def get_theme_preset(theme_name: str) -> dict:
    k = (theme_name or 'cyan').strip().lower()
    return dict(THEME_PRESETS.get(k, THEME_PRESETS['cyan']))


def toggle_internet_state(enabled: bool) -> dict:
    perms = set_internet_enabled(bool(enabled))
    return {'internet_enabled': bool(perms.get('internet_enabled', False)), 'internet_research': bool(perms.get('internet_research', False)), 'permissions': perms}
