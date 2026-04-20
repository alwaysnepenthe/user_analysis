from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class AnalysisRun(Base):
    __tablename__ = "analysis_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_file: Mapped[str] = mapped_column(String(255))
    analysis_start: Mapped[date] = mapped_column(Date)
    analysis_end: Mapped[date] = mapped_column(Date)
    online_window_minutes: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(32), default="completed")
    total_events: Mapped[int] = mapped_column(BigInteger, default=0)
    total_pv: Mapped[int] = mapped_column(BigInteger, default=0)
    total_uv: Mapped[int] = mapped_column(BigInteger, default=0)
    total_fav: Mapped[int] = mapped_column(BigInteger, default=0)
    total_cart: Mapped[int] = mapped_column(BigInteger, default=0)
    total_buy: Mapped[int] = mapped_column(BigInteger, default=0)
    total_buy_users: Mapped[int] = mapped_column(BigInteger, default=0)
    avg_pv_per_user: Mapped[float] = mapped_column(Float, default=0.0)
    avg_buy_per_user: Mapped[float] = mapped_column(Float, default=0.0)
    payment_rate: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    completed_at: Mapped[datetime] = mapped_column(DateTime)

    daily_metrics: Mapped[list["DailyMetric"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    hourly_metrics: Mapped[list["HourlyMetric"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    item_metrics: Mapped[list["ItemMetric"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    online_snapshots: Mapped[list["OnlineUserSnapshot"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    user_segments: Mapped[list["UserSegmentMetric"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    decision_funnel_steps: Mapped[list["DecisionFunnelStep"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    decision_item_opportunities: Mapped[list["DecisionItemOpportunity"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    decision_item_opportunity_examples: Mapped[list["DecisionItemOpportunityExample"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    decision_user_operations: Mapped[list["DecisionUserOperation"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    decision_insights: Mapped[list["DecisionInsight"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )


class DailyMetric(Base):
    __tablename__ = "daily_metrics"
    __table_args__ = (UniqueConstraint("run_id", "stat_date", name="uq_daily_metrics_run_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("analysis_runs.id", ondelete="CASCADE"))
    stat_date: Mapped[date] = mapped_column(Date)
    pv_count: Mapped[int] = mapped_column(BigInteger, default=0)
    uv_count: Mapped[int] = mapped_column(BigInteger, default=0)
    fav_count: Mapped[int] = mapped_column(BigInteger, default=0)
    cart_count: Mapped[int] = mapped_column(BigInteger, default=0)
    buy_count: Mapped[int] = mapped_column(BigInteger, default=0)
    buy_user_count: Mapped[int] = mapped_column(BigInteger, default=0)
    avg_pv_per_user: Mapped[float] = mapped_column(Float, default=0.0)
    avg_buy_per_user: Mapped[float] = mapped_column(Float, default=0.0)
    payment_rate: Mapped[float] = mapped_column(Float, default=0.0)

    run: Mapped["AnalysisRun"] = relationship(back_populates="daily_metrics")


class HourlyMetric(Base):
    __tablename__ = "hourly_metrics"
    __table_args__ = (UniqueConstraint("run_id", "stat_hour", name="uq_hourly_metrics_run_hour"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("analysis_runs.id", ondelete="CASCADE"))
    stat_hour: Mapped[int] = mapped_column(Integer)
    pv_count: Mapped[int] = mapped_column(BigInteger, default=0)
    uv_count: Mapped[int] = mapped_column(BigInteger, default=0)
    fav_count: Mapped[int] = mapped_column(BigInteger, default=0)
    cart_count: Mapped[int] = mapped_column(BigInteger, default=0)
    buy_count: Mapped[int] = mapped_column(BigInteger, default=0)
    buy_user_count: Mapped[int] = mapped_column(BigInteger, default=0)
    avg_pv_per_user: Mapped[float] = mapped_column(Float, default=0.0)
    avg_buy_per_user: Mapped[float] = mapped_column(Float, default=0.0)
    payment_rate: Mapped[float] = mapped_column(Float, default=0.0)

    run: Mapped["AnalysisRun"] = relationship(back_populates="hourly_metrics")


class ItemMetric(Base):
    __tablename__ = "item_metrics"
    __table_args__ = (UniqueConstraint("run_id", "item_id", name="uq_item_metrics_run_item"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("analysis_runs.id", ondelete="CASCADE"))
    item_id: Mapped[int] = mapped_column(BigInteger)
    item_category_id: Mapped[int] = mapped_column(BigInteger)
    total_events: Mapped[int] = mapped_column(BigInteger, default=0)
    total_pv: Mapped[int] = mapped_column(BigInteger, default=0)
    total_fav: Mapped[int] = mapped_column(BigInteger, default=0)
    total_cart: Mapped[int] = mapped_column(BigInteger, default=0)
    total_buy: Mapped[int] = mapped_column(BigInteger, default=0)
    last_event_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    run: Mapped["AnalysisRun"] = relationship(back_populates="item_metrics")


class OnlineUserSnapshot(Base):
    __tablename__ = "online_user_snapshots"
    __table_args__ = (
        UniqueConstraint("run_id", "snapshot_time", name="uq_online_user_snapshots_run_time"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("analysis_runs.id", ondelete="CASCADE"))
    snapshot_time: Mapped[datetime] = mapped_column(DateTime)
    online_user_count: Mapped[int] = mapped_column(Integer, default=0)

    run: Mapped["AnalysisRun"] = relationship(back_populates="online_snapshots")


class UserSegmentMetric(Base):
    __tablename__ = "user_segment_metrics"
    __table_args__ = (
        UniqueConstraint("run_id", "segment_name", name="uq_user_segment_metrics_run_segment"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("analysis_runs.id", ondelete="CASCADE"))
    segment_name: Mapped[str] = mapped_column(String(64))
    user_count: Mapped[int] = mapped_column(Integer, default=0)
    avg_recency_days: Mapped[float] = mapped_column(Float, default=0.0)
    avg_frequency: Mapped[float] = mapped_column(Float, default=0.0)

    run: Mapped["AnalysisRun"] = relationship(back_populates="user_segments")


class DecisionFunnelStep(Base):
    __tablename__ = "decision_funnel_steps"
    __table_args__ = (
        UniqueConstraint("run_id", "step_key", name="uq_decision_funnel_steps_run_key"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("analysis_runs.id", ondelete="CASCADE"))
    step_key: Mapped[str] = mapped_column(String(32))
    step_label: Mapped[str] = mapped_column(String(64))
    step_order: Mapped[int] = mapped_column(Integer)
    description: Mapped[str] = mapped_column(Text)
    value: Mapped[int] = mapped_column(BigInteger, default=0)
    from_previous_rate: Mapped[float] = mapped_column(Float, default=0.0)
    from_start_rate: Mapped[float] = mapped_column(Float, default=0.0)
    dropoff_count: Mapped[int] = mapped_column(BigInteger, default=0)

    run: Mapped["AnalysisRun"] = relationship(back_populates="decision_funnel_steps")


class DecisionItemOpportunity(Base):
    __tablename__ = "decision_item_opportunities"
    __table_args__ = (
        UniqueConstraint("run_id", "opportunity_key", name="uq_decision_item_opportunities_run_key"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("analysis_runs.id", ondelete="CASCADE"))
    opportunity_key: Mapped[str] = mapped_column(String(32))
    label: Mapped[str] = mapped_column(String(64))
    color: Mapped[str] = mapped_column(String(16))
    description: Mapped[str] = mapped_column(Text)
    action_hint: Mapped[str] = mapped_column(Text)
    item_count: Mapped[int] = mapped_column(BigInteger, default=0)
    avg_conversion_rate: Mapped[float] = mapped_column(Float, default=0.0)

    run: Mapped["AnalysisRun"] = relationship(back_populates="decision_item_opportunities")


class DecisionItemOpportunityExample(Base):
    __tablename__ = "decision_item_opportunity_examples"
    __table_args__ = (
        UniqueConstraint(
            "run_id",
            "opportunity_key",
            "rank",
            name="uq_decision_item_opportunity_examples_run_key_rank",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("analysis_runs.id", ondelete="CASCADE"))
    opportunity_key: Mapped[str] = mapped_column(String(32))
    rank: Mapped[int] = mapped_column(Integer)
    item_id: Mapped[int] = mapped_column(BigInteger)
    item_category_id: Mapped[int] = mapped_column(BigInteger)
    pv_count: Mapped[int] = mapped_column(BigInteger, default=0)
    fav_count: Mapped[int] = mapped_column(BigInteger, default=0)
    cart_count: Mapped[int] = mapped_column(BigInteger, default=0)
    buy_count: Mapped[int] = mapped_column(BigInteger, default=0)
    conversion_rate: Mapped[float] = mapped_column(Float, default=0.0)

    run: Mapped["AnalysisRun"] = relationship(back_populates="decision_item_opportunity_examples")


class DecisionUserOperation(Base):
    __tablename__ = "decision_user_operations"
    __table_args__ = (
        UniqueConstraint("run_id", "operation_key", name="uq_decision_user_operations_run_key"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("analysis_runs.id", ondelete="CASCADE"))
    operation_key: Mapped[str] = mapped_column(String(32))
    label: Mapped[str] = mapped_column(String(64))
    color: Mapped[str] = mapped_column(String(16))
    priority: Mapped[str] = mapped_column(String(32))
    description: Mapped[str] = mapped_column(Text)
    action_hint: Mapped[str] = mapped_column(Text)
    source_segment_name: Mapped[str] = mapped_column(String(64))
    user_count: Mapped[int] = mapped_column(BigInteger, default=0)
    user_share: Mapped[float] = mapped_column(Float, default=0.0)
    avg_recency_days: Mapped[float] = mapped_column(Float, default=0.0)
    avg_frequency: Mapped[float] = mapped_column(Float, default=0.0)

    run: Mapped["AnalysisRun"] = relationship(back_populates="decision_user_operations")


class DecisionInsight(Base):
    __tablename__ = "decision_insights"
    __table_args__ = (
        UniqueConstraint("run_id", "section_key", name="uq_decision_insights_run_section"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("analysis_runs.id", ondelete="CASCADE"))
    section_key: Mapped[str] = mapped_column(String(32))
    title: Mapped[str] = mapped_column(String(128))
    focus: Mapped[str] = mapped_column(Text)
    observation: Mapped[str] = mapped_column(Text)
    action: Mapped[str] = mapped_column(Text)

    run: Mapped["AnalysisRun"] = relationship(back_populates="decision_insights")
