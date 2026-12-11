import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from app.knowledge.db import init_db, save_note, search_notes
from app.local_agent import ask_local_llama
from app.ollama_config import get_ollama_settings

BASE_DIR = Path(__file__).resolve().parent.parent
LIBRARY_DIR = BASE_DIR / "knowledge_library"
LECTURES_DIR = LIBRARY_DIR / "lectures"
NOTES_DIR = LIBRARY_DIR / "notes"
TRANSCRIPTS_DIR = LIBRARY_DIR / "transcripts"
HISTORY_FILE = LIBRARY_DIR / "learning_history.json"


def _slugify(text: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", text.strip())
    return cleaned.strip("_")[:40] or "item"


def _fallback_extract_concepts(text: str, limit: int = 8) -> list[str]:
    words = re.findall(r"\b[A-Za-z][A-Za-z0-9_.-]{2,}\b", text)
    stop = {
        "the", "and", "for", "with", "that", "this", "from", "into", "your",
        "have", "will", "are", "was", "were", "been", "about", "there", "their",
        "which", "when", "what", "where", "how", "can", "could", "should", "would",
    }
    seen: list[str] = []
    for w in words:
        lw = w.lower()
        if lw not in stop and w not in seen:
            seen.append(w)
        if len(seen) >= limit:
            break
    return seen


def _fallback_summary(text: str) -> str:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    joined = " ".join(lines)
    if len(joined) <= 500:
        return joined or "(خالی مواد)"
    return joined[:497].rstrip() + "..."


class ContinuousLearningEngine:
    """Local-first engine for learning from lectures, tutorials, and recordings."""

    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir = Path(base_dir) if base_dir else BASE_DIR
        self.library_dir = self.base_dir / "knowledge_library"
        self.lectures_dir = self.library_dir / "lectures"
        self.notes_dir = self.library_dir / "notes"
        self.transcripts_dir = self.library_dir / "transcripts"
        self.history_path = self.library_dir / "learning_history.json"
        self._ensure_dirs()
        init_db()

    def _ensure_dirs(self) -> None:
        for d in (self.lectures_dir, self.notes_dir, self.transcripts_dir):
            d.mkdir(parents=True, exist_ok=True)
        if not self.history_path.exists():
            self.history_path.write_text("[]", encoding="utf-8")

    def load_history(self) -> list[dict[str, Any]]:
        try:
            data = json.loads(self.history_path.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _append_history(self, record: dict[str, Any]) -> None:
        items = self.load_history()
        items.insert(0, record)
        self.history_path.write_text(
            json.dumps(items[:200], indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def ingest_source_file(self, source_path: Path, source_type: str = "lecture") -> tuple[str, str]:
        p = Path(source_path)
        if not p.exists() or not p.is_file():
            raise FileNotFoundError(f"Source file not found: {p}")

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = f"{stamp}_{_slugify(p.stem)}{p.suffix or '.txt'}"

        if source_type == "recording":
            target_dir = self.transcripts_dir
        else:
            target_dir = self.lectures_dir

        copied_path = target_dir / safe_name
        copied_path.write_bytes(p.read_bytes())

        if p.suffix.lower() in {".txt", ".md", ".py", ".json", ".log", ".srt", ".vtt", ".csv"}:
            text_content = p.read_text(encoding="utf-8", errors="replace").strip()
        else:
            text_content = (
                f"Recorded/media file stored locally: {p.name} ({p.stat().st_size} bytes). "
                "Attach or add transcript text to extract detailed technical notes."
            )
        return p.stem, text_content

    def learn_from_content(
        self,
        title: str,
        content: str,
        source_type: str = "lecture",
        model: str | None = None,
        use_llm: bool = True,
    ) -> dict[str, Any]:
        clean_title = (title or "Untitled Learning Session").strip()
        clean_content = (content or "").strip()
        if not clean_content:
            raise ValueError("Learning content cannot be empty.")

        settings = get_ollama_settings()
        active_model = (model or settings.get("model") or "qwen2.5:3b").strip()

        summary = ""
        concepts: list[str] = []
        used_llm = False

        if use_llm:
            try:
                prompt = (
                    "Create concise structured study notes, a short summary, and up to 6 key technical concepts "
                    f"from this {source_type} titled '{clean_title}':\n\n{clean_content[:4000]}"
                )
                ai_out = ask_local_llama(prompt=prompt, model=active_model)
                if ai_out and ai_out.strip():
                    summary = ai_out.strip()
                    used_llm = True
            except Exception:
                used_llm = False

        if not summary:
            summary = _fallback_summary(clean_content)

        concepts = _fallback_extract_concepts(f"{clean_title}\n{summary}\n{clean_content}")

        note_payload = (
            f"[{source_type.upper()}] Summary:\n{summary}\n\n"
            f"Key Concepts: {', '.join(concepts) if concepts else 'General'}"
        )
        note_id = save_note(title=clean_title, content=note_payload)

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        md_file = self.notes_dir / f"{note_id}_{stamp}_{_slugify(clean_title)}.md"
        md_body = (
            f"# {clean_title}\n\n"
            f"- **Type:** {source_type}\n"
            f"- **SQLite Note ID:** {note_id}\n"
            f"- **Generated:** {datetime.now().isoformat(timespec='seconds')}\n"
            f"- **Concepts:** {', '.join(concepts)}\n\n"
            f"## Summary & Study Notes\n\n{summary}\n"
        )
        md_file.write_text(md_body, encoding="utf-8")

        record = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "title": clean_title,
            "source_type": source_type,
            "note_id": note_id,
            "note_file": str(md_file),
            "concepts": concepts,
            "used_llm": used_llm,
        }
        self._append_history(record)
        return {
            **record,
            "summary": summary,
        }

    def query_knowledge(self, keyword: str = "") -> list[tuple]:
        return search_notes(keyword)
