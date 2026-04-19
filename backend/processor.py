from __future__ import annotations

import json
import time
from os import getenv
from pathlib import Path

from .config import get_settings
from .runtime import wait_for_database, wait_for_file
from .service import AnalyticsPipelineService


def main() -> None:
    settings = get_settings()
    db_wait_timeout = int(getenv("DB_WAIT_TIMEOUT_SECONDS", "300"))
    file_wait_timeout = int(getenv("FILE_WAIT_TIMEOUT_SECONDS", "300"))
    process_interval = int(getenv("PROCESS_INTERVAL_SECONDS", "3600"))
    heartbeat_path = Path(getenv("PROCESSOR_HEARTBEAT_PATH", "/tmp/processor-heartbeat.json"))

    wait_for_database(settings.database_url, timeout_seconds=db_wait_timeout)
    wait_for_file(settings.csv_path, timeout_seconds=file_wait_timeout)

    while True:
        result = AnalyticsPipelineService(settings).run()
        heartbeat_path.parent.mkdir(parents=True, exist_ok=True)
        heartbeat_path.write_text(json.dumps(result, ensure_ascii=False, default=str), encoding="utf-8")
        print(f"[processor] analysis run completed: run_id={result['run_id']}")

        if process_interval <= 0:
            return

        print(f"[processor] sleeping for {process_interval} seconds")
        time.sleep(process_interval)


if __name__ == "__main__":
    main()
