from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from os import getenv
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    app_name: str
    api_prefix: str
    database_url: str
    csv_path: Path
    analysis_start: str
    analysis_end: str
    online_window_minutes: int
    csv_chunk_size: int


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings(
        app_name=getenv("APP_NAME", "user-analysis-service"),
        api_prefix=getenv("API_PREFIX", "/api/v1"),
        database_url=getenv(
            "DATABASE_URL",
            "mysql+pymysql://root:password@127.0.0.1:3306/user_analysis?charset=utf8mb4",
        ),
        csv_path=Path(getenv("CSV_PATH", "UserBehavior.csv")),
        analysis_start=getenv("ANALYSIS_START", "2017-11-25"),
        analysis_end=getenv("ANALYSIS_END", "2017-12-03"),
        online_window_minutes=int(getenv("ONLINE_WINDOW_MINUTES", "5")),
        csv_chunk_size=int(getenv("CSV_CHUNK_SIZE", "200000")),
    )
