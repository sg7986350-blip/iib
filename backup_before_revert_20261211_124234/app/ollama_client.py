import json
import os
import urllib.error
import urllib.request
from pathlib import Path

from app.ollama_config import get_ollama_settings


class OllamaClientError(RuntimeError):
    """Raised when local Ollama cannot fulfill a request."""


def generate_local_response(prompt: str, model: str | None = None, timeout: int = 60) -> str:
    clean_prompt = (prompt or "").strip()
    if not clean_prompt:
        raise ValueError("Prompt cannot be empty.")

    settings = get_ollama_settings()
    base_url = settings["base_url"].rstrip("/")
    chosen_model = (model or settings["model"] or "qwen2.5:3b").strip()
    eff_timeout = max(15, int(os.getenv("OLLAMA_TIMEOUT", str(timeout))))

    payload = {
        "model": chosen_model,
        "prompt": clean_prompt,
        "stream": False,
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url}/api/generate",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=eff_timeout) as resp:
            raw_body = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace") if exc.fp else str(exc)
        raise OllamaClientError(f"Ollama HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise OllamaClientError(
            f"Could not connect to Ollama at {base_url}. Ensure 'ollama serve' is running. Details: {exc.reason}"
        ) from exc
    except TimeoutError as exc:
        raise OllamaClientError(f"Ollama request timed out after {eff_timeout}s for model '{chosen_model}'.") from exc

    try:
        parsed = json.loads(raw_body)
    except json.JSONDecodeError as exc:
        raise OllamaClientError("Invalid JSON response from Ollama.") from exc

    if isinstance(parsed, dict) and parsed.get("error"):
        raise OllamaClientError(str(parsed["error"]))

    response_text = parsed.get("response") if isinstance(parsed, dict) else None
    if not isinstance(response_text, str) or not response_text.strip():
        raise OllamaClientError("Ollama returned an empty response.")

    return response_text.strip()
