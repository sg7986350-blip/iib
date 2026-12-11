import tempfile
import unittest
from pathlib import Path

from app.knowledge.learning_engine import ContinuousLearningEngine


class TestLearningEngine(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.engine = ContinuousLearningEngine(base_dir=Path(self._tmp.name))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_learn_from_lecture_and_save_history(self) -> None:
        result = self.engine.learn_from_content(
            title="Python Async Architecture",
            content="Asyncio event loops schedule non-blocking coroutines and tasks efficiently.",
            source_type="lecture",
            use_llm=False,
        )
        self.assertGreater(result["note_id"], 0)
        self.assertTrue(Path(result["note_file"]).exists())
        self.assertIn("Asyncio", result["concepts"])

        history = self.engine.load_history()
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["title"], "Python Async Architecture")

    def test_ingest_recording_or_lecture_file(self) -> None:
        src = Path(self._tmp.name) / "tutorial_transcript.txt"
        src.write_text("Step 1: Backup project. Step 2: Run unit tests.", encoding="utf-8")
        title, text = self.engine.ingest_source_file(src, source_type="recording")
        self.assertEqual(title, "tutorial_transcript")
        self.assertIn("Backup project", text)

        res = self.engine.learn_from_content(title=title, content=text, source_type="recording", use_llm=False)
        self.assertTrue((Path(self._tmp.name) / "knowledge_library" / "transcripts").exists())
        self.assertTrue(Path(res["note_file"]).exists())

    def test_reject_empty_content(self) -> None:
        with self.assertRaises(ValueError):
            self.engine.learn_from_content(title="Empty", content="   ", use_llm=False)


if __name__ == "__main__":
    unittest.main()
