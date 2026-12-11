from app.ollama_client import generate_local_response
from app.ollama_config import get_ollama_settings

DEFAULT_SYSTEM_PROMPT = (
    "You are a helpful local AI assistant for Personal AI Learning & Working Agent. "
    "Respond clearly in Urdu or English as appropriate, without using paid cloud APIs."
)


def ask_local_llama(prompt: str, model: str | None = None, system_prompt: str = DEFAULT_SYSTEM_PROMPT) -> str:
    settings = get_ollama_settings()
    chosen_model = (model or settings["model"] or "qwen2.5:3b").strip()
    if not chosen_model:
        raise ValueError("Llama model name is not set yet. Set OLLAMA_MODEL or pass model name.")

    full_prompt = f"{system_prompt}\n\nUser: {prompt}\nAssistant:"
    return generate_local_response(
        prompt=full_prompt,
        model=chosen_model,
    )
