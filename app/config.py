from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


def load_env_file(env_path: Path) -> None:
    if not env_path.exists():
        return
    for line in env_path.read_text().splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


@dataclass
class Settings:
    app_host: str
    app_port: int
    database_path: Path
    google_api_key: Optional[str]
    google_model: str


def get_settings() -> Settings:
    env_path = Path(".env")
    load_env_file(env_path)
    database_path = Path(os.getenv("DATABASE_PATH", "./data/research_notes.db")).expanduser()
    return Settings(
        app_host=os.getenv("APP_HOST", "127.0.0.1"),
        app_port=int(os.getenv("APP_PORT", "8000")),
        database_path=database_path,
        google_api_key=os.getenv("GOOGLE_API_KEY") or None,
        google_model=os.getenv("GOOGLE_MODEL", "gemini-2.5-flash"),
    )
