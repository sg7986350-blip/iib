from __future__ import annotations

import os
import subprocess
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
APP_DATA_DIR = BASE_DIR / "data"
ICON_PATH = APP_DATA_DIR / "personal_ai_companion.ico"
APP_NAME = "Personal AI Companion"


def ensure_app_icon(icon_path: Path | None = None) -> Path:
    target = Path(icon_path) if icon_path else ICON_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        from PIL import Image, ImageDraw  # type: ignore

        img = Image.new("RGBA", (256, 256), (6, 12, 26, 255))
        draw = ImageDraw.Draw(img)
        draw.ellipse((24, 24, 232, 232), outline=(0, 229, 255, 255), width=10)
        draw.ellipse((54, 54, 202, 202), fill=(18, 34, 72, 255), outline=(157, 78, 221, 255), width=6)
        draw.ellipse((96, 86, 160, 150), fill=(30, 56, 110, 255), outline=(244, 247, 255, 255), width=4)
        draw.ellipse((110, 108, 122, 120), fill=(0, 229, 255, 255))
        draw.ellipse((134, 108, 146, 120), fill=(0, 229, 255, 255))
        draw.arc((106, 118, 150, 140), start=15, end=165, fill=(0, 229, 255, 255), width=4)
        img.save(target, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (32, 32), (16, 16)])
        return target
    except Exception:
        if not target.exists():
            target.write_bytes(b"")
        return target


def _launcher_command_parts() -> tuple[str, str]:
    venv_pythonw = BASE_DIR / "venv" / "Scripts" / "pythonw.exe"
    venv_python = BASE_DIR / "venv" / "Scripts" / "python.exe"
    exe = str(venv_pythonw if venv_pythonw.exists() else venv_python)
    args = f'-m app.desktop_launcher'
    return exe, args


def create_windows_shortcut(shortcut_path: Path, description: str = APP_NAME) -> Path:
    dest = Path(shortcut_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    icon_file = ensure_app_icon()
    exe, args = _launcher_command_parts()
    if os.name == "nt":
        ps = (
            "$ws = New-Object -ComObject WScript.Shell; "
            f"$sc = $ws.CreateShortcut('{str(dest).replace(chr(39), chr(39)*2)}'); "
            f"$sc.TargetPath = '{exe.replace(chr(39), chr(39)*2)}'; "
            f"$sc.Arguments = '{args}'; "
            f"$sc.WorkingDirectory = '{str(BASE_DIR).replace(chr(39), chr(39)*2)}'; "
            f"$sc.IconLocation = '{str(icon_file).replace(chr(39), chr(39)*2)},0'; "
            f"$sc.Description = '{description.replace(chr(39), chr(39)*2)}'; "
            "$sc.Save();"
        )
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, timeout=20)
    else:
        dest.write_text(f"{exe} {args}\n", encoding="utf-8")
    return dest


def get_desktop_shortcut_path() -> Path:
    desktop = Path(os.path.join(os.path.expanduser("~"), "Desktop"))
    return desktop / f"{APP_NAME}.lnk"


def get_start_menu_shortcut_path() -> Path:
    appdata = os.getenv("APPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Roaming")
    return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / f"{APP_NAME}.lnk"


def get_startup_shortcut_path() -> Path:
    appdata = os.getenv("APPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Roaming")
    return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / f"{APP_NAME}.lnk"


def install_desktop_and_start_menu_shortcuts() -> dict[str, str]:
    d_path = create_windows_shortcut(get_desktop_shortcut_path(), f"{APP_NAME} Desktop App")
    m_path = create_windows_shortcut(get_start_menu_shortcut_path(), f"{APP_NAME} Start Menu App")
    return {"desktop_shortcut": str(d_path), "start_menu_shortcut": str(m_path)}


def is_windows_startup_enabled() -> bool:
    return get_startup_shortcut_path().exists()


def set_windows_startup_enabled(enabled: bool, approved: bool = False) -> dict[str, object]:
    if not approved:
        raise PermissionError("Explicit user approval is required to modify Windows startup.")
    sp = get_startup_shortcut_path()
    if enabled:
        create_windows_shortcut(sp, f"{APP_NAME} (User Approved Startup)")
        status = "enabled"
    else:
        if sp.exists():
            sp.unlink()
        status = "disabled"
    stamp = datetime.now().isoformat(timespec="seconds")
    return {"status": status, "startup_shortcut": str(sp), "updated_at": stamp}
