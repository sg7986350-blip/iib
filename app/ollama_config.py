import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DEFAULT_OLLAMA_BASE_URL = "http://127.0.0.1:11434"


def get_ollama_settings() -> dict[str, str]:
    base_url = (os.getenv("OLLAMA_BASE_URL") or DEFAULT_OLLAMA_BASE_URL).strip()
    model = (os.getenv("OLLAMA_MODEL") or "").strip()
    return {
        "base_url": base_url.rstrip("/") or DEFAULT_OLLAMA_BASE_URL,
        "model": model,
    }
