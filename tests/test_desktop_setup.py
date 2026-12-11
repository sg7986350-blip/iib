import tempfile
import unittest
from pathlib import Path

from app.desktop_setup import (
    create_windows_shortcut,
    ensure_app_icon,
    set_windows_startup_enabled,
)


class TestDesktopSetup(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_icon_creation_and_approval_gate(self) -> None:
        ico = ensure_app_icon(self.root / "app.ico")
        self.assertTrue(ico.exists())
        self.assertGreater(ico.stat().st_size, 0)

        with self.assertRaises(PermissionError):
            set_windows_startup_enabled(True, approved=False)

    def test_shortcut_file_created_in_temp_dir(self) -> None:
        sc = create_windows_shortcut(self.root / "Companion Test.lnk", "Test Shortcut")
        self.assertTrue(sc.exists())


if __name__ == "__main__":
    unittest.main()
