import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from app.knowledge.db import init_db, save_note, search_notes

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

SYSTEM_INSTRUCTION = (
    "You are a helpful Personal AI Learning & Working Agent. "
    "Respond clearly in the user's language (Urdu or English, or natural bilingual mix when helpful). "
    "Keep explanations practical, concise, and structured."
)

def ask_gemini(prompt: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return (
            "GEMINI_API_KEY ابھی .env فائل میں سیٹ نہیں ہے۔ "
            "آپ پھر بھی /save اور /notes استعمال کر سکتے ہیں، یا .env میں GEMINI_API_KEY شامل کر کے AI چیٹ شروع کر سکتے ہیں۔"
        )
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config={"system_instruction": SYSTEM_INSTRUCTION},
    )
    return response.text or "(خالی جواب آیا)"

def run_cli():
    init_db()
    print("=== Personal AI Learning & Working Agent (Prototype) ===")
    print("کمانڈز: /save عنوان | متن  |  /notes [تلاش]  |  exit")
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

        try:
            reply = ask_gemini(user_input)
            print(f"\nایجنٹ / Agent> {reply}")
        except Exception as exc:
            print(f"\nAI کال میں مسئلہ آیا: {exc}")

if __name__ == "__main__":
    run_cli()
