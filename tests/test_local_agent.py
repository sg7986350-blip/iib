import io
import json
import unittest
from unittest.mock import patch

from app.local_agent import ask_local_llama


class _FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class TestLocalAgent(unittest.TestCase):
    def test_ask_local_llama_reaches_real_client_without_typeerror(self) -> None:
        body = json.dumps({"response": "I am your local assistant."}).encode("utf-8")
        with patch("app.ollama_client.urllib.request.urlopen", return_value=_FakeResp(body)):
            reply = ask_local_llama("What is your name?", model="qwen2.5:3b")
        self.assertEqual(reply, "I am your local assistant.")

    def test_model_falls_back_when_not_set(self) -> None:
        body = json.dumps({"response": "ok"}).encode("utf-8")
        with patch("app.local_agent.get_ollama_settings", return_value={"base_url": "http://127.0.0.1:11434", "model": ""}):
            with patch("app.ollama_client.urllib.request.urlopen", return_value=_FakeResp(body)):
                self.assertEqual(ask_local_llama("hi"), "ok")


if __name__ == "__main__":
    unittest.main()
