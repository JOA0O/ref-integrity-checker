"""Run with python -m unittest discover -s tests -p test_desktop_state.py."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from desktop_state import DesktopState


class DesktopPersistenceTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.store = DesktopState(root / "config.json", root / "history.json",
                                  {"theme": "light", "lang": "en"})

    def test_history_concurrency_and_limit(self):
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(self.store.append_history, ({"id": i} for i in range(50))))
        self.assertEqual({e["id"] for e in self.store.load_history()}, set(range(50)))
        self.store.append_history({"id": "新报告"})
        items = self.store.load_history()
        self.assertEqual(len(items), 50)
        self.assertEqual(items[0]["id"], "新报告")

    def test_settings_merge(self):
        def save(patch):
            self.store.save_settings(patch, lambda cur: None)
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(save, [{"theme": "dark", "unknown": 1}, {"lang": "zh"}]))
        self.assertEqual(self.store.load_settings(), {"theme": "dark", "lang": "zh"})

    def test_failed_replace_keeps_original(self):
        self.store.append_history({"id": 1})
        with patch("desktop_state.os.replace", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                self.store.append_history({"id": 2})
        self.assertEqual(self.store.load_history(), [{"id": 1}])
        self.assertFalse(list(self.store.history.parent.glob("*.tmp")))

    def test_corrupt_history_preserved(self):
        self.store.history.write_bytes(b"[")
        self.assertEqual(self.store.load_history(), [])
        with self.assertRaises(ValueError):
            self.store.append_history({})
        self.assertEqual(self.store.history.read_bytes(), b"[")

    def test_invalid_settings_preserved(self):
        self.store.config.write_bytes(b"[]")
        self.assertEqual(self.store.load_settings(), self.store.defaults)
        with self.assertRaises(ValueError):
            self.store.save_settings({}, lambda cur: None)
        self.assertEqual(self.store.config.read_bytes(), b"[]")
