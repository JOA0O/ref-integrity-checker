"""Per-process serialization and crash-safe replacement for desktop JSON state."""
import json
import os
from pathlib import Path
import tempfile
from threading import RLock

HISTORY_LIMIT = 50


def _replace_json(path: Path, value) -> None:
    # Same directory keeps the final rename on one filesystem, including Windows.
    tmp = tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, prefix=path.name + ".",
        suffix=".tmp", delete=False,
    )
    try:
        with tmp:
            json.dump(value, tmp, ensure_ascii=False, indent=2, allow_nan=False)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def _read(path, expected):
    try:
        with path.open(encoding="utf-8") as stream:
            value = json.load(stream)
    except FileNotFoundError:
        return expected()
    if not isinstance(value, expected):
        raise ValueError(f"Unexpected JSON structure in {path.name}")
    return value


class DesktopState:
    def __init__(self, config, history, defaults):
        self.config = config
        self.history = history
        self.defaults = defaults
        self.lock = RLock()

    def _settings(self):
        saved = _read(self.config, dict)
        return {k: saved.get(k, v) for k, v in self.defaults.items()}

    def load_settings(self):
        with self.lock:
            try:
                return self._settings()
            except (OSError, ValueError):
                return dict(self.defaults)

    def save_settings(self, patch, normalize):
        with self.lock:
            # Never replace unreadable state with fallback defaults.
            current = self._settings()
            current.update({k: patch[k] for k in self.defaults if k in patch})
            normalize(current)
            _replace_json(self.config, current)
            return current

    def load_history(self):
        with self.lock:
            try:
                return _read(self.history, list)[:HISTORY_LIMIT]
            except (OSError, ValueError):
                return []

    def append_history(self, entry):
        with self.lock:
            items = _read(self.history, list)
            _replace_json(self.history, [entry, *items[:HISTORY_LIMIT - 1]])
