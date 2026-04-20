from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from .analytics import AnalysisResult, CsvAnalyticsProcessor
from .config import Settings, get_settings
from .database import SessionLocal, create_tables
from .models import (
    AnalysisRun,
    DailyMetric,
    DecisionFunnelStep,
    DecisionInsight,
    DecisionItemOpportunity,
    DecisionItemOpportunityExample,
    DecisionUserOperation,
    HourlyMetric,
    ItemMetric,
    OnlineUserSnapshot,
    UserSegmentMetric,
)


class AnalyticsPipelineService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def run(self) -> dict[str, Any]:
        create_tables()
        processor = CsvAnalyticsProcessor(
            csv_path=self.settings.csv_path,
            analysis_start=self.settings.analysis_start,
            analysis_end=self.settings.analysis_end,
            online_window_minutes=self.settings.online_window_minutes,
            chunk_size=self.settings.csv_chunk_size,
        )
        result = processor.run()

        with SessionLocal() as session:
            run = self._persist_result(session, result)
            session.commit()
            return self._serialize_run(run)

    def _persist_result(self, session: Session, result: AnalysisResult) -> AnalysisRun:
        run = AnalysisRun(
            source_file=result.source_file,
            analysis_start=result.analysis_start,
            analysis_end=result.analysis_end,
            online_window_minutes=result.online_window_minutes,
            status="completed",
            total_events=result.overview["total_events"],
            total_pv=result.overview["total_pv"],
            total_uv=result.overview["total_uv"],
            total_fav=result.overview["total_fav"],
            total_cart=result.overview["total_cart"],
            total_buy=result.overview["total_buy"],
            total_buy_users=result.overview["total_buy_users"],
            avg_pv_per_user=result.overview["avg_pv_per_user"],
            avg_buy_per_user=result.overview["avg_buy_per_user"],
            payment_rate=result.overview["payment_rate"],
            completed_at=datetime.now(),
        )
        session.add(run)
        session.flush()

        self._bulk_insert(
            session,
            DailyMetric,
            [{**row, "run_id": run.id} for row in result.daily_metrics],
        )
        self._bulk_insert(
            session,
            HourlyMetric,
            [{**row, "run_id": run.id} for row in result.hourly_metrics],
        )
        self._bulk_insert(
            session,
            ItemMetric,
            [{**row, "run_id": run.id} for row in result.item_metrics],
        )
        self._bulk_insert(
            session,
            OnlineUserSnapshot,
            [{**row, "run_id": run.id} for row in result.online_user_snapshots],
        )
        self._bulk_insert(
            session,
            UserSegmentMetric,
            [{**row, "run_id": run.id} for row in result.user_segments],
        )
        self._bulk_insert(
            session,
            DecisionFunnelStep,
            [{**row, "run_id": run.id} for row in result.decision_funnel_steps],
        )
        self._bulk_insert(
            session,
            DecisionItemOpportunity,
            [{**row, "run_id": run.id} for row in result.decision_item_opportunities],
        )
        self._bulk_insert(
            session,
            DecisionItemOpportunityExample,
            [{**row, "run_id": run.id} for row in result.decision_item_opportunity_examples],
        )
        self._bulk_insert(
            session,
            DecisionUserOperation,
            [{**row, "run_id": run.id} for row in result.decision_user_operations],
        )
        self._bulk_insert(
            session,
            DecisionInsight,
            [{**row, "run_id": run.id} for row in result.decision_insights],
        )

        session.refresh(run)
        return run

    @staticmethod
    def _bulk_insert(
        session: Session,
        model: type[Any],
        rows: list[dict[str, Any]],
        batch_size: int = 10_000,
    ) -> None:
        if not rows:
            return
        for index in range(0, len(rows), batch_size):
            session.bulk_insert_mappings(model, rows[index : index + batch_size])

    @staticmethod
    def _serialize_run(run: AnalysisRun) -> dict[str, Any]:
        return {
            "run_id": run.id,
            "status": run.status,
            "source_file": run.source_file,
            "analysis_start": run.analysis_start,
            "analysis_end": run.analysis_end,
            "online_window_minutes": run.online_window_minutes,
            "total_events": run.total_events,
            "total_pv": run.total_pv,
            "total_uv": run.total_uv,
            "total_fav": run.total_fav,
            "total_cart": run.total_cart,
            "total_buy": run.total_buy,
            "total_buy_users": run.total_buy_users,
            "avg_pv_per_user": run.avg_pv_per_user,
            "avg_buy_per_user": run.avg_buy_per_user,
            "payment_rate": run.payment_rate,
            "completed_at": run.completed_at,
        }


class AnalyticsQueryService:
    BEHAVIOR_COLUMN_MAP = {
        "pv": ItemMetric.total_pv,
        "fav": ItemMetric.total_fav,
        "cart": ItemMetric.total_cart,
        "buy": ItemMetric.total_buy,
    }

    def __init__(self, session: Session) -> None:
        self.session = session

    def get_latest_run(self) -> AnalysisRun | None:
        statement = select(AnalysisRun).order_by(desc(AnalysisRun.id)).limit(1)
        return self.session.scalar(statement)

    def get_overview(self) -> dict[str, Any] | None:
        run = self.get_latest_run()
        if run is None:
            return None
        return AnalyticsPipelineService._serialize_run(run)

    def get_daily_metrics(self) -> list[dict[str, Any]]:
        run = self.get_latest_run()
        if run is None:
            return []
        statement = (
            select(DailyMetric)
            .where(DailyMetric.run_id == run.id)
            .order_by(DailyMetric.stat_date)
        )
        rows = self.session.scalars(statement).all()
        return [
            {
                "run_id": row.run_id,
                "stat_date": row.stat_date,
                "pv_count": row.pv_count,
                "uv_count": row.uv_count,
                "fav_count": row.fav_count,
                "cart_count": row.cart_count,
                "buy_count": row.buy_count,
                "buy_user_count": row.buy_user_count,
                "avg_pv_per_user": row.avg_pv_per_user,
                "avg_buy_per_user": row.avg_buy_per_user,
                "payment_rate": row.payment_rate,
            }
            for row in rows
        ]

    def get_hourly_metrics(self) -> list[dict[str, Any]]:
        run = self.get_latest_run()
        if run is None:
            return []
        statement = (
            select(HourlyMetric)
            .where(HourlyMetric.run_id == run.id)
            .order_by(HourlyMetric.stat_hour)
        )
        rows = self.session.scalars(statement).all()
        return [
            {
                "run_id": row.run_id,
                "stat_hour": row.stat_hour,
                "pv_count": row.pv_count,
                "uv_count": row.uv_count,
                "fav_count": row.fav_count,
                "cart_count": row.cart_count,
                "buy_count": row.buy_count,
                "buy_user_count": row.buy_user_count,
                "avg_pv_per_user": row.avg_pv_per_user,
                "avg_buy_per_user": row.avg_buy_per_user,
                "payment_rate": row.payment_rate,
            }
            for row in rows
        ]

    def get_top_items(self, behavior_type: str = "pv", limit: int = 10) -> list[dict[str, Any]]:
        run = self.get_latest_run()
        if run is None:
            return []

        behavior_type = behavior_type.lower()
        metric_column = self.BEHAVIOR_COLUMN_MAP.get(behavior_type)
        if metric_column is None:
            raise ValueError(f"Unsupported behavior type: {behavior_type}")

        statement = (
            select(ItemMetric)
            .where(ItemMetric.run_id == run.id)
            .order_by(desc(metric_column), desc(ItemMetric.total_events), ItemMetric.item_id)
            .limit(limit)
        )
        rows = self.session.scalars(statement).all()
        return [
            {
                "run_id": row.run_id,
                "item_id": row.item_id,
                "item_category_id": row.item_category_id,
                "behavior_type": behavior_type,
                "metric_value": getattr(row, f"total_{behavior_type}"),
                "total_events": row.total_events,
                "total_pv": row.total_pv,
                "total_fav": row.total_fav,
                "total_cart": row.total_cart,
                "total_buy": row.total_buy,
                "last_event_at": row.last_event_at,
            }
            for row in rows
        ]

    def get_latest_online_users(self) -> dict[str, Any] | None:
        run = self.get_latest_run()
        if run is None:
            return None

        statement = (
            select(OnlineUserSnapshot)
            .where(OnlineUserSnapshot.run_id == run.id)
            .order_by(desc(OnlineUserSnapshot.snapshot_time))
            .limit(1)
        )
        row = self.session.scalar(statement)
        if row is None:
            return None

        return {
            "run_id": row.run_id,
            "snapshot_time": row.snapshot_time,
            "online_user_count": row.online_user_count,
        }

    def get_online_timeline(self, limit: int = 120) -> list[dict[str, Any]]:
        run = self.get_latest_run()
        if run is None:
            return []

        statement = (
            select(OnlineUserSnapshot)
            .where(OnlineUserSnapshot.run_id == run.id)
            .order_by(desc(OnlineUserSnapshot.snapshot_time))
            .limit(limit)
        )
        rows = list(reversed(self.session.scalars(statement).all()))
        return [
            {
                "run_id": row.run_id,
                "snapshot_time": row.snapshot_time,
                "online_user_count": row.online_user_count,
            }
            for row in rows
        ]

    def get_user_segments(self) -> list[dict[str, Any]]:
        run = self.get_latest_run()
        if run is None:
            return []

        statement = (
            select(UserSegmentMetric)
            .where(UserSegmentMetric.run_id == run.id)
            .order_by(desc(UserSegmentMetric.user_count), UserSegmentMetric.segment_name)
        )
        rows = self.session.scalars(statement).all()
        return [
            {
                "run_id": row.run_id,
                "segment_name": row.segment_name,
                "user_count": row.user_count,
                "avg_recency_days": row.avg_recency_days,
                "avg_frequency": row.avg_frequency,
            }
            for row in rows
        ]
