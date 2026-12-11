from app.knowledge.db import init_db, save_note, search_notes
from app.knowledge_assistant import answer_with_local_notes
from app.local_agent import ask_local_llama
from app.ollama_config import get_ollama_settings


def run_local_cli() -> None:
    init_db()
    settings = get_ollama_settings()
    model_name = settings["model"] or "qwen2.5:3b"
    print(f"=== Local Personal AI Agent ({model_name}) ===")
    print("کمانڈز: /save عنوان | متن  |  /notes [تلاش]  |  /ask-notes سوال  |  exit")

    while True:
        try:
            user_input = input("\nآپ / You> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nاللہ حافظ!")
            break

        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit", "/exit"}:
            print("اللہ حافظ!")
            break
        if user_input.startswith("/save "):
            payload = user_input[6:].strip()
            if "|" in payload:
                title, content = [part.strip() for part in payload.split("|", 1)]
            else:
                title, content = "Quick Note", payload
            if not content:
                print("براہِ کرم نوٹ کا متن لکھیں۔")
                continue
            note_id = save_note(title, content)
            print(f"نوٹ محفوظ ہو گیا (ID: {note_id}): {title}")
            continue
        if user_input.startswith("/notes"):
            keyword = user_input[6:].strip()
            rows = search_notes(keyword)
            if not rows:
                print("کوئی نوٹ نہیں ملا۔")
            else:
                for r_id, title, content, created_at in rows:
                    print(f"[{r_id}] ({created_at}) {title}: {content}")
            continue
        if user_input.startswith("/ask-notes "):
            question = user_input[11:].strip()
            if not question:
                print("براہِ کرم نوٹس کے بارے میں سوال لکھیں۔")
                continue
            try:
                reply = answer_with_local_notes(question=question, model=model_name)
                print(f"\nمقامی ایجنٹ (Notes)> {reply}")
            except Exception as exc:
                print(f"\nمقامی کال میں مسئلہ آیا: {exc}")
            continue

        try:
            reply = ask_local_llama(prompt=user_input, model=model_name)
            print(f"\nمقامی ایجنٹ> {reply}")
        except Exception as exc:
            print(f"\nمقامی کال میں مسئلہ آیا: {exc}")


if __name__ == "__main__":
    run_local_cli()
