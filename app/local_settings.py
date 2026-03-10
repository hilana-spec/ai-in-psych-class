from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional


class LocalSettingsStore:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> Dict[str, Any]:
        if not self.path.exists():
            return {}
        try:
            return json.loads(self.path.read_text())
        except json.JSONDecodeError:
            return {}

    def save(self, values: Dict[str, Any]) -> None:
        current = self.load()
        current.update(values)
        self.path.write_text(json.dumps(current, indent=2))

    def get_google_api_key(self) -> Optional[str]:
        value = self.load().get("google_api_key")
        return value or None

    def has_google_api_key(self) -> bool:
        return bool(self.get_google_api_key())
