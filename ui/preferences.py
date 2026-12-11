"""Non-sensitive per-user UI preferences stored outside SQLite."""

import json
from pathlib import Path
from threading import RLock


class PreferencesStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._lock = RLock()

    def load(self, user_id: int) -> dict[str, str]:
        with self._lock:
            if not self.path.exists():
                return {}
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                return {}
        values = data.get(str(user_id), {})
        return dict(values) if isinstance(values, dict) else {}

    def save(self, user_id: int, *, language: str, appearance: str) -> None:
        with self._lock:
            data: dict[str, object] = {}
            if self.path.exists():
                try:
                    loaded = json.loads(self.path.read_text(encoding="utf-8"))
                    if isinstance(loaded, dict):
                        data = loaded
                except (OSError, json.JSONDecodeError):
                    data = {}
            data[str(user_id)] = {
                "language": language,
                "appearance": appearance,
            }
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix(".tmp")
            temporary.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            temporary.replace(self.path)
