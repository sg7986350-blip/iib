from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any

from app.security.permission_gate import PermissionDeniedError, PermissionGate
from app.vision.companion_vision import ApprovalRequiredError, CompanionVisionController

BASE_DIR = Path(__file__).resolve().parent.parent


class CompanionComputerActions:
    """Permission-gated and approval-checked computer actions for the companion."""

    def __init__(
        self,
        base_dir: Path | None = None,
        gate: PermissionGate | None = None,
        vision: CompanionVisionController | None = None,
    ) -> None:
        self.base_dir = Path(base_dir) if base_dir else BASE_DIR
        self.gate = gate or PermissionGate(base_dir=self.base_dir)
        self.vision = vision or CompanionVisionController(permission_gate=self.gate)

    def search_files(self, query: str, max_results: int = 25) -> list[str]:
        clean = (query or "").strip().lower()
        if not clean:
            raise ValueError("Search query cannot be empty.")
        skip = {"venv", ".git", "__pycache__", "backups"}
        matches: list[str] = []
        for root_dir, dir_names, file_names in os.walk(self.base_dir):
            dir_names[:] = [d for d in dir_names if d not in skip]
            for fn in sorted(file_names):
                full = Path(root_dir, fn)
                rel = str(full.relative_to(self.base_dir))
                if clean in fn.lower() or clean in rel.lower():
                    matches.append(rel)
                    if len(matches) >= max_results:
                        return matches
        return matches

    def launch_approved_app(self, app_target: str, approved: bool = False, reason: str = "") -> dict[str, Any]:
        target = (app_target or "").strip()
        if not target:
            raise ValueError("Application target cannot be empty.")
        if not approved:
            msg = f"Launch of '{target}' blocked: explicit user approval required."
            self.gate.log_error(msg, context="companion_actions")
            raise ApprovalRequiredError(msg)
        if not reason.strip():
            raise ValueError("A reason is required for launching an application.")

        self.gate.log_audit(f"Approved app launch requested: {target} ({reason})", actor="user")
        if os.name == "nt":
            subprocess.Popen(["cmd", "/c", "start", "", target], shell=False)
        else:
            subprocess.Popen([target], shell=False)
        return {"status": "launched", "target": target, "reason": reason}

    def click_approved(self, x: int, y: int, approved: bool = False, reason: str = "") -> dict[str, Any]:
        return self.vision.perform_approved_mouse_click(x=x, y=y, approved=approved, reason=reason)

    def type_approved(self, text: str, approved: bool = False, reason: str = "") -> dict[str, Any]:
        return self.vision.perform_approved_keyboard_type(text=text, approved=approved, reason=reason)
