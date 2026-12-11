import unittest
from unittest.mock import patch

from app.knowledge_assistant import answer_with_local_notes


class TestKnowledgeAssistant(unittest.TestCase):
    def test_answer_with_local_notes_returns_response(self) -> None:
        with patch("app.knowledge_assistant.search_notes", return_value=[(1, "Sample Note", "Local architecture note", "2026-12-11")]), \
             patch("app.knowledge_assistant.ask_local_llama", return_value="Summary of local note."):
            answer = answer_with_local_notes("Summarize my saved local notes briefly.", model="qwen2.5:3b")
            self.assertIn("Summary of local note.", answer)


if __name__ == "__main__":
    unittest.main()
