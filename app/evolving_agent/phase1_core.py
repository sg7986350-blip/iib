from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.local_agent import ask_local_llama
from app.ollama_config import get_ollama_settings
from app.security.permission_gate import PermissionGate


class Phase1EvolvingCore:
    """Modular Phase 1 core: local chat history, persistent local memory, activity log & safe defaults."""

    PHASE_ROADMAP = [
        {"phase": "Phase 1", "title": "Basic Chat, History & Local Memory", "status": "Active"},
        {"phase": "Phase 2", "title": "File Reading, Docs & Knowledge Base", "status": "Pending Approval"},
        {"phase": "Phase 3", "title": "Python Tools, File Search & Gated Launch", "status": "Pending Approval"},
        {"phase": "Phase 4", "title": "Course Learning, Skills & Module Proposals", "status": "Pending Approval"},
        {"phase": "Phase 5", "title": "Voice Interaction & Approved Automation", "status": "Pending Approval"},
    ]

    def __init__(self, base_dir: Path, gate: PermissionGate | None = None) -> None:
        self.base_dir = Path(base_dir)
        self.data_dir = self.base_dir / "data" / "evolving_phase1"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.store_path = self.data_dir / "phase1_state.json"
        self.log_path = self.data_dir / "activity_log.jsonl"
        self.gate = gate or PermissionGate(base_dir=self.base_dir)
        self._lock = threading.Lock()
        self._enforce_safe_sensor_defaults()
        self._state = self._load_state()

    def _enforce_safe_sensor_defaults(self) -> None:
        for cap in ("camera_access", "microphone_access", "screen_capture"):
            try:
                self.gate.set_permission(cap, False, reason="phase1_safe_default")
            except Exception:
                pass
        try:
            if self.gate.get_recording_status().get("microphone"):
                self.gate.set_recording_indicator("microphone", False)
        except Exception:
            pass

    def _default_state(self) -> dict[str, Any]:
        settings = get_ollama_settings()
        model = os.getenv("OLLAMA_MODEL", "").strip() or settings.get("model") or "qwen2.5:3b"
        return {
            "agent_name": "Evolving Chat Agent",
            "model": model,
            "messages": [],
            "memories": [],
            "integrated_modules": ["phase1_chat_memory"],
        }

    def _load_state(self) -> dict[str, Any]:
        if not self.store_path.exists():
            state = self._default_state()
            self._write_state(state)
            return state
        try:
            raw = json.loads(self.store_path.read_text(encoding="utf-8"))
        except Exception:
            raw = {}
        base = self._default_state()
        base.update({k: v for k, v in raw.items() if k in base})
        if not isinstance(base["messages"], list):
            base["messages"] = []
        if not isinstance(base["memories"], list):
            base["memories"] = []
        if not isinstance(base["integrated_modules"], list) or not base["integrated_modules"]:
            base["integrated_modules"] = ["phase1_chat_memory"]
        return base

    def _write_state(self, state: dict[str, Any]) -> None:
        self.store_path.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")

    def log_activity(self, event: str, detail: str = "") -> None:
        entry = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "event": event,
            "detail": detail,
        }
        with self._lock:
            with self.log_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def get_model(self) -> str:
        return str(self._state.get("model") or "qwen2.5:3b")

    def set_model(self, model_name: str) -> str:
        clean = (model_name or "").strip()
        if not clean:
            return self.get_model()
        with self._lock:
            self._state["model"] = clean
            self._write_state(self._state)
        self.log_activity("model_updated", clean)
        return clean

    def remember_note(self, note: str) -> str:
        clean = " ".join((note or "").split()).strip()
        if not clean:
            return ""
        with self._lock:
            if clean not in self._state["memories"]:
                self._state["memories"].append(clean)
                self._state["memories"] = self._state["memories"][-50:]
                self._write_state(self._state)
        self.log_activity("memory_saved", clean[:120])
        return clean

    def append_message(self, role: str, text: str) -> dict[str, str]:
        msg = {
            "role": role,
            "text": text,
            "time": datetime.now().strftime("%I:%M %p"),
        }
        with self._lock:
            self._state["messages"].append(msg)
            self._state["messages"] = self._state["messages"][-200:]
            self._write_state(self._state)
        self.log_activity("chat_message", f"{role}:{len(text)}c")
        return msg

    def clear_conversation(self) -> None:
        with self._lock:
            self._state["messages"] = []
            self._write_state(self._state)
        self.log_activity("conversation_cleared", "")

    def get_messages(self) -> list[dict[str, str]]:
        return list(self._state["messages"])

    def get_memories(self) -> list[str]:
        return list(self._state["memories"])

    def generate_reply(self, user_prompt: str) -> str:
        memories = self.get_memories()[-5:]
        recent_turns = self.get_messages()[-6:]
        parts: list[str] = []
        if memories:
            parts.append("Saved local memories: " + " | ".join(memories))
        if recent_turns:
            history_lines = [f"{m['role']}: {m['text']}" for m in recent_turns]
            parts.append("Recent conversation:\n" + "\n".join(history_lines))
        parts.append("Current message: " + user_prompt)
        full_prompt = "\n\n".join(parts)
        reply = ask_local_llama(prompt=full_prompt, model=self.get_model())
        self.log_activity("llm_reply", f"len={len(reply)}")
        return reply

    def emergency_halt(self) -> dict[str, Any]:
        self._enforce_safe_sensor_defaults()
        self.log_activity("emergency_stop", "generation_and_sensors_halted")
        return {
            "sensors_off": True,
            "active_phase": "Phase 1",
        }
