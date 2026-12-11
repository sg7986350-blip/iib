from __future__ import annotations

import os
import sys
import tkinter as tk
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
LOGS_DIR = BASE_DIR / "logs"
LAUNCHER_LOG = LOGS_DIR / "launcher.log"


def _log_launch(msg: str) -> None:
    try:
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with LAUNCHER_LOG.open("a", encoding="utf-8") as fh:
            fh.write(f"[{stamp}] {msg}\n")
    except Exception:
        pass


def main() -> None:
    os.chdir(BASE_DIR)
    if str(BASE_DIR) not in sys.path:
        sys.path.insert(0, str(BASE_DIR))

    from app.desktop_setup import ensure_app_icon
    from app.security.permission_gate import PermissionGate
    from app.ui.studio_companion import StudioCompanionDashboard

    icon_file = ensure_app_icon()
    gate = PermissionGate(base_dir=BASE_DIR)
    gate.log_audit("Studio Companion launched (sensors remain OFF until explicitly enabled)", actor="user")
    _log_launch(f"Launched Personal AI Companion Studio with icon={icon_file}")

    root = tk.Tk()
    if icon_file.exists() and icon_file.stat().st_size > 0 and os.name == "nt":
        try:
            root.iconbitmap(default=str(icon_file))
        except Exception:
            pass
    StudioCompanionDashboard(root=root, gate=gate)
    root.mainloop()


if __name__ == "__main__":
    main()
