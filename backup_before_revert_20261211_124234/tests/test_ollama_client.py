import os
from app.ollama_client import generate_local_response

model_name = os.getenv("OLLAMA_MODEL", "").strip()
if not model_name:
    print("OLLAMA_MODEL سیٹ نہیں ہے۔ ماڈل کا نام سیٹ کر کے دوبارہ چلائیں۔")
else:
    reply = generate_local_response("Reply in one short sentence: Local Llama test passed.", model=model_name)
    print("جواب:", reply)
