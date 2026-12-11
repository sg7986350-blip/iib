import tempfile
import unittest
from pathlib import Path

from app.companion_core import CompanionCoreEngine
from app.knowledge.learning_engine import ContinuousLearningEngine
from app.security.permission_gate import PermissionGate


class TestCompanionCore(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "sample_folder").mkdir()
        (self.root / "sample_folder" / "notes.txt").write_text("Remember project deadline", encoding="utf-8")
        self.gate = PermissionGate(base_dir=self.root)
        self.learner = ContinuousLearningEngine(base_dir=self.root)
        self.core = CompanionCoreEngine(base_dir=self.root, gate=self.gate, learner=self.learner)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_memory_inspect_and_lecture_integration(self) -> None:
        self.core.remember_fact("User prefers E drive storage")
        self.core.remember_turn("Hi", "Hello!", mood="Warm")
        recalled = self.core.recall("drive")
        self.assertIn("User prefers E drive storage", recalled["facts"])
        self.assertEqual(len(recalled["recent_turns"]), 1)

        info = self.core.inspect_location(str(self.root / "sample_folder"))
        self.assertTrue(info["exists"])
        self.assertEqual(info["item_count"], 1)

        report = self.core.integrate_lecture_or_course(
            title="Voice & System Audio Lecture",
            content="This lecture covers stt, system audio loopback, and memory rag for AI agents.",
            use_llm=False,
        )
        self.assertGreater(report["note_id"], 0)
        self.assertFalse(report["auto_code_edit_allowed"])
        self.assertIn("voice_stt", report["detected_areas"])


if __name__ == "__main__":
    unittest.main()
