from __future__ import annotations

import time
from pathlib import Path

from sqlalchemy import create_engine, text


def wait_for_file(file_path: Path, timeout_seconds: int = 300, interval_seconds: int = 2) -> Path:
    deadline = time.time() + timeout_seconds
    resolved_path = Path(file_path)

    while time.time() < deadline:
        if resolved_path.exists():
            return resolved_path
        print(f"[runtime] waiting for file: {resolved_path}")
        time.sleep(interval_seconds)

    raise TimeoutError(f"Timed out waiting for file: {resolved_path}")


def wait_for_database(database_url: str, timeout_seconds: int = 300, interval_seconds: int = 2) -> None:
    deadline = time.time() + timeout_seconds
    engine = create_engine(database_url, pool_pre_ping=True, future=True)

    while time.time() < deadline:
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            print("[runtime] database connection ready")
            return
        except Exception as exc:  # pragma: no cover - runtime polling
            print(f"[runtime] waiting for database: {exc}")
            time.sleep(interval_seconds)

    raise TimeoutError("Timed out waiting for database")
