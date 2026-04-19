from __future__ import annotations

import json
import shutil
import time
from os import getenv
from pathlib import Path


def sync_file(source_path: Path, target_path: Path) -> dict[str, str | int | float]:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_path, target_path)
    payload = {
        "source_path": str(source_path),
        "target_path": str(target_path),
        "size_bytes": target_path.stat().st_size,
        "synced_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    return payload


def main() -> None:
    source_path = Path(getenv("SOURCE_LOG_PATH", "/seed/UserBehavior.csv"))
    target_path = Path(getenv("TARGET_LOG_PATH", "/data/raw/UserBehavior.csv"))
    mode = getenv("COLLECTOR_MODE", "watch").lower()
    poll_seconds = int(getenv("COLLECTOR_POLL_SECONDS", "30"))
    heartbeat_path = Path(getenv("COLLECTOR_HEARTBEAT_PATH", "/tmp/collector-heartbeat.json"))

    if mode not in {"once", "watch"}:
        raise ValueError(f"Unsupported COLLECTOR_MODE: {mode}")

    last_signature: tuple[int, int] | None = None

    while True:
        if not source_path.exists():
            print(f"[collector] source file not found: {source_path}")
            time.sleep(poll_seconds)
            continue

        signature = (int(source_path.stat().st_mtime), source_path.stat().st_size)
        if signature != last_signature:
            heartbeat = sync_file(source_path, target_path)
            heartbeat_path.parent.mkdir(parents=True, exist_ok=True)
            heartbeat_path.write_text(json.dumps(heartbeat, ensure_ascii=False), encoding="utf-8")
            print(f"[collector] synced log file to {target_path}")
            last_signature = signature
        else:
            print("[collector] source file unchanged")

        if mode == "once":
            return

        time.sleep(poll_seconds)


if __name__ == "__main__":
    main()
