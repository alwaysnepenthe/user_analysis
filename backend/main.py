from __future__ import annotations

from os import getenv

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .config import Settings, get_settings
from .decisions import DecisionDashboardService
from .database import create_tables, get_session
from .explanations import AnalyticsExplanationService, build_glossary_terms
from .service import AnalyticsPipelineService, AnalyticsQueryService


settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0")
cors_allow_origins = [origin.strip() for origin in getenv("CORS_ALLOW_ORIGINS", "*").split(",") if origin.strip()]
allow_all_origins = cors_allow_origins == ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if allow_all_origins else cors_allow_origins,
    allow_credentials=not allow_all_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    create_tables()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post(f"{settings.api_prefix}/pipeline/run")
def run_pipeline(app_settings: Settings = Depends(get_settings)) -> dict:
    try:
        return AnalyticsPipelineService(app_settings).run()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get(f"{settings.api_prefix}/overview")
def get_overview(session: Session = Depends(get_session)) -> dict:
    payload = AnalyticsQueryService(session).get_overview()
    if payload is None:
        raise HTTPException(status_code=404, detail="No analysis data available. Run the pipeline first.")
    return payload


@app.get(f"{settings.api_prefix}/trends/daily")
def get_daily_metrics(session: Session = Depends(get_session)) -> list[dict]:
    return AnalyticsQueryService(session).get_daily_metrics()


@app.get(f"{settings.api_prefix}/trends/hourly")
def get_hourly_metrics(session: Session = Depends(get_session)) -> list[dict]:
    return AnalyticsQueryService(session).get_hourly_metrics()


@app.get(f"{settings.api_prefix}/items/top")
def get_top_items(
    behavior_type: str = Query(default="pv", pattern="^(pv|fav|cart|buy)$"),
    limit: int = Query(default=10, ge=1, le=100),
    session: Session = Depends(get_session),
) -> list[dict]:
    return AnalyticsQueryService(session).get_top_items(behavior_type=behavior_type, limit=limit)


@app.get(f"{settings.api_prefix}/online-users/latest")
def get_latest_online_users(session: Session = Depends(get_session)) -> dict:
    payload = AnalyticsQueryService(session).get_latest_online_users()
    if payload is None:
        raise HTTPException(status_code=404, detail="No online user snapshot available.")
    return payload


@app.get(f"{settings.api_prefix}/online-users/timeline")
def get_online_timeline(
    limit: int = Query(default=120, ge=1, le=1_440),
    session: Session = Depends(get_session),
) -> list[dict]:
    return AnalyticsQueryService(session).get_online_timeline(limit=limit)


@app.get(f"{settings.api_prefix}/segments")
def get_user_segments(session: Session = Depends(get_session)) -> list[dict]:
    return AnalyticsQueryService(session).get_user_segments()


@app.get(f"{settings.api_prefix}/glossary")
def get_glossary() -> dict[str, list[dict[str, str]]]:
    return {"terms": build_glossary_terms()}


@app.get(f"{settings.api_prefix}/insights/dashboard")
def get_dashboard_insights(
    behavior_type: str = Query(default="pv", pattern="^(pv|fav|cart|buy)$"),
    limit: int = Query(default=10, ge=1, le=100),
    session: Session = Depends(get_session),
) -> dict[str, dict]:
    return AnalyticsExplanationService(session).get_dashboard_insights(
        behavior_type=behavior_type,
        limit=limit,
    )


@app.get(f"{settings.api_prefix}/decisions/dashboard")
def get_dashboard_decisions(session: Session = Depends(get_session)) -> dict[str, dict]:
    return DecisionDashboardService(session).get_dashboard_decisions()


def run() -> None:
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=False)


if __name__ == "__main__":
    run()
