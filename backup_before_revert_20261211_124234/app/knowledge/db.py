import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path("database") / "knowledge.db"

def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                language TEXT DEFAULT 'ur/en',
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()

def save_note(title: str, content: str, language: str = "ur/en") -> int:
    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            "INSERT INTO notes (title, content, language, created_at) VALUES (?, ?, ?, ?)",
            (title, content, language, datetime.now().isoformat(timespec="seconds"))
        )
        conn.commit()
        return cur.lastrowid

def search_notes(keyword: str = ""):
    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        if keyword.strip():
            rows = conn.execute(
                "SELECT id, title, content, created_at FROM notes WHERE title LIKE ? OR content LIKE ? ORDER BY id DESC",
                (f"%{keyword}%", f"%{keyword}%")
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, title, content, created_at FROM notes ORDER BY id DESC LIMIT 10"
            ).fetchall()
        return rows

if __name__ == "__main__":
    note_id = save_note("پہلا ٹیسٹ نوٹ (First Test Note)", "یہ مقامی SQLite نالج بیس کا کامیاب ٹیسٹ ہے۔")
    print(f"Saved Note ID: {note_id}")
    print("Notes in DB:", search_notes())
