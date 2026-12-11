from app.knowledge.db import search_notes
from app.local_agent import ask_local_llama


def answer_with_local_notes(question: str, model: str | None = None, limit: int = 5) -> str:
    rows = search_notes(question)
    if not rows:
        rows = search_notes("")[:limit]
    else:
        rows = rows[:limit]

    if rows:
        context_lines = [f"- [{title}] ({created_at}): {content}" for _, title, content, created_at in rows]
        context_block = "\n".join(context_lines)
        prompt = (
            "Use the following local notes as reference context when helpful:\n"
            f"{context_block}\n\n"
            f"Question: {question}"
        )
    else:
        prompt = question

    return ask_local_llama(prompt=prompt, model=model)
