from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

from app.knowledge.db import search_notes
from app.knowledge.learning_engine import ContinuousLearningEngine
from app.security.permission_gate import PermissionGate

BASE_DIR = Path(__file__).resolve().parent.parent


class CompanionCoreEngine:
    """Unified memory, path inspection, and lecture-to-capability integration engine."""

    CAPABILITY_KEYWORDS: dict[str, list[str]] = {
        "voice_stt": ["speech to text", "stt", "whisper", "voice command", "wake word"],
        "system_audio": ["system audio", "loopback", "speaker audio", "youtube lecture", "audio capture"],
        "screen_vision": ["screen capture", "screenshot", "screen understanding", "ocr", "vision"],
        "computer_automation": ["mouse", "keyboard", "app launcher", "automation", "workflow", "file search"],
        "memory_rag": ["memory", "long-term memory", "context", "recall", "knowledge base", "rag"],
        "self_upgrade": ["self-improvement", "upgrade", "code generation", "agentic", "planning"],
    }

    def __init__(
        self,
        base_dir: Path | None = None,
        gate: PermissionGate | None = None,
        learner: ContinuousLearningEngine | None = None,
    ) -> None:
        self.base_dir = Path(base_dir) if base_dir else BASE_DIR
        self.gate = gate or PermissionGate(base_dir=self.base_dir)
        self.learner = learner or ContinuousLearningEngine(base_dir=self.base_dir)
        self.memory_file = self.base_dir / "data" / "companion_memory.json"
        self.memory_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.memory_file.exists():
            self.memory_file.write_text(json.dumps({"turns": [], "facts": []}, indent=2), encoding="utf-8")

    def remember_turn(self, user_text: str, assistant_text: str, mood: str = "Warm") -> None:
        data = self._load_memory()
        data["turns"].append(
            {
                "timestamp": datetime.now().isoformat(timespec="seconds"),
                "mood": mood,
                "user": user_text.strip(),
                "assistant": assistant_text.strip()[:1000],
            }
        )
        data["turns"] = data["turns"][-100:]
        self.memory_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def remember_fact(self, fact: str) -> dict[str, Any]:
        clean = (fact or "").strip()
        if not clean:
            raise ValueError("Fact cannot be empty.")
        data = self._load_memory()
        entry = {"timestamp": datetime.now().isoformat(timespec="seconds"), "fact": clean}
        data["facts"].append(entry)
        data["facts"] = data["facts"][-200:]
        self.memory_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        self.gate.log_audit(f"Remembered fact: {clean[:120]}", actor="user")
        return entry

    def recall(self, query: str, limit: int = 5) -> dict[str, Any]:
        q = (query or "").strip().lower()
        data = self._load_memory()
        matched_facts = [
            f["fact"] for f in reversed(data.get("facts", []))
            if not q or q in f.get("fact", "").lower()
        ][:limit]
        all_turns = list(reversed(data.get("turns", [])))
        filtered_turns = [
            t for t in all_turns
            if not q or q in t.get("user", "").lower() or q in t.get("assistant", "").lower()
        ]
        matched_turns = (filtered_turns or all_turns)[:limit]
        notes: list[dict[str, Any]] = []
        try:
            db_path = self.base_dir / "database" / "knowledge.db"
            if db_path.exists():
                notes = search_notes(query or "", db_path=db_path)[:limit]
        except Exception:
            notes = []
        return {
            "facts": matched_facts,
            "recent_turns": list(reversed(matched_turns)),
            "notes": notes,
        }

    def inspect_location(self, target_path: str, max_items: int = 30) -> dict[str, Any]:
        raw = (target_path or "").strip().strip('"').strip("'")
        if not raw:
            raise ValueError("Please provide a file or folder path to inspect.")
        p = Path(raw)
        if not p.is_absolute():
            p = (self.base_dir / p).resolve()
        if not p.exists():
            return {"exists": False, "path": str(p), "message": "Path does not exist."}

        if p.is_file():
            preview = ""
            if p.suffix.lower() in {".txt", ".md", ".py", ".json", ".log", ".csv", ".yaml", ".yml"}:
                try:
                    preview = p.read_text(encoding="utf-8", errors="ignore")[:1200]
                except Exception:
                    preview = ""
            return {
                "exists": True,
                "type": "file",
                "path": str(p),
                "size_bytes": p.stat().st_size,
                "modified": datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds"),
                "preview": preview,
            }

        entries: list[dict[str, Any]] = []
        try:
            for item in sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))[:max_items]:
                entries.append(
                    {
                        "name": item.name,
                        "type": "dir" if item.is_dir() else "file",
                        "size_bytes": item.stat().st_size if item.is_file() else 0,
                    }
                )
        except PermissionError as exc:
            return {"exists": True, "type": "dir", "path": str(p), "error": str(exc), "entries": []}

        return {
            "exists": True,
            "type": "dir",
            "path": str(p),
            "item_count": len(entries),
            "entries": entries,
        }

    def integrate_lecture_or_course(
        self,
        title: str,
        content: str,
        model: str = "qwen2.5:3b",
        use_llm: bool = False,
    ) -> dict[str, Any]:
        learned = self.learner.learn_from_content(
            title=title,
            content=content,
            source_type="course_lecture",
            model=model,
            use_llm=use_llm,
        )
        lower_c = (content or "").lower()
        detected_areas: list[str] = []
        for area, kws in self.CAPABILITY_KEYWORDS.items():
            if any(kw in lower_c for kw in kws):
                detected_areas.append(area)

        upgrade_suggestions = [
            f"Area '{area}': compare lecture concepts against existing module and propose code update with backup + user approval."
            for area in detected_areas
        ]
        if not upgrade_suggestions:
            upgrade_suggestions.append(
                "Saved structured lecture notes & concepts into Knowledge Base; review key takeaways to plan next module."
            )

        plan_dir = self.base_dir / "data" / "upgrade_plans"
        plan_dir.mkdir(parents=True, exist_ok=True)
        plan_path = plan_dir / f"lecture_integration_{learned['note_id']}.json"
        report = {
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "note_id": learned["note_id"],
            "title": learned["title"],
            "summary": learned["summary"],
            "detected_areas": detected_areas,
            "upgrade_suggestions_requiring_approval": upgrade_suggestions,
            "auto_code_edit_allowed": False,
        }
        plan_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        self.gate.log_audit(f"Integrated lecture '{learned['title']}' into KB & upgrade plan (approval required for code changes)", actor="user")
        report["plan_file"] = str(plan_path)
        return report

    def _load_memory(self) -> dict[str, Any]:
        try:
            data = json.loads(self.memory_file.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data.setdefault("turns", [])
                data.setdefault("facts", [])
                return data
        except Exception:
            pass
        return {"turns": [], "facts": []}
