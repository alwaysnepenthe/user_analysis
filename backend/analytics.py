from __future__ import annotations

from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .decision_support import (
    SEGMENT_LABELS as DECISION_SEGMENT_LABELS,
    build_funnel_decision,
    build_item_opportunity_decision,
    build_user_operation_decision,
)


COLUMN_NAMES = ["user_id", "item_id", "item_category_id", "behavior_type", "timestamp"]
VALID_BEHAVIORS = {"pv", "fav", "cart", "buy"}
SEGMENT_LABELS = {
    222: "重要价值客户",
    122: "重要保持客户",
    212: "重要发展客户",
    112: "重要挽留客户",
}


SEGMENT_LABELS = DECISION_SEGMENT_LABELS


@dataclass
class MetricAccumulator:
    pv_count: int = 0
    fav_count: int = 0
    cart_count: int = 0
    buy_count: int = 0
    pv_users: set[int] = field(default_factory=set)
    buy_users: set[int] = field(default_factory=set)

    def add_count(self, behavior_type: str, value: int) -> None:
        if behavior_type == "pv":
            self.pv_count += value
        elif behavior_type == "fav":
            self.fav_count += value
        elif behavior_type == "cart":
            self.cart_count += value
        elif behavior_type == "buy":
            self.buy_count += value


@dataclass
class ItemAccumulator:
    item_category_id: int
    total_events: int = 0
    total_pv: int = 0
    total_fav: int = 0
    total_cart: int = 0
    total_buy: int = 0
    last_event_at: datetime | None = None

    def add_count(self, behavior_type: str, value: int) -> None:
        self.total_events += value
        if behavior_type == "pv":
            self.total_pv += value
        elif behavior_type == "fav":
            self.total_fav += value
        elif behavior_type == "cart":
            self.total_cart += value
        elif behavior_type == "buy":
            self.total_buy += value


@dataclass
class RfmAccumulator:
    buy_count: int = 0
    last_buy_at: datetime | None = None


@dataclass
class AnalysisResult:
    source_file: str
    analysis_start: date
    analysis_end: date
    online_window_minutes: int
    overview: dict[str, Any]
    daily_metrics: list[dict[str, Any]]
    hourly_metrics: list[dict[str, Any]]
    item_metrics: list[dict[str, Any]]
    online_user_snapshots: list[dict[str, Any]]
    user_segments: list[dict[str, Any]]
    decision_funnel_steps: list[dict[str, Any]]
    decision_item_opportunities: list[dict[str, Any]]
    decision_item_opportunity_examples: list[dict[str, Any]]
    decision_user_operations: list[dict[str, Any]]
    decision_insights: list[dict[str, Any]]


class CsvAnalyticsProcessor:
    def __init__(
        self,
        csv_path: Path,
        analysis_start: str,
        analysis_end: str,
        online_window_minutes: int = 5,
        chunk_size: int = 200_000,
    ) -> None:
        self.csv_path = Path(csv_path)
        self.analysis_start = pd.Timestamp(analysis_start).normalize()
        self.analysis_end = pd.Timestamp(analysis_end).normalize()
        self.analysis_end_exclusive = self.analysis_end + pd.Timedelta(days=1)
        self.online_window_minutes = online_window_minutes
        self.chunk_size = chunk_size
        self.overview = MetricAccumulator()
        self.total_events = 0
        self.daily_buckets: defaultdict[date, MetricAccumulator] = defaultdict(MetricAccumulator)
        self.hourly_buckets: defaultdict[int, MetricAccumulator] = defaultdict(MetricAccumulator)
        self.item_buckets: dict[int, ItemAccumulator] = {}
        self.minute_users: defaultdict[pd.Timestamp, set[int]] = defaultdict(set)
        self.rfm_buckets: dict[int, RfmAccumulator] = {}

    def run(self) -> AnalysisResult:
        if not self.csv_path.exists():
            raise FileNotFoundError(f"CSV file not found: {self.csv_path}")

        for chunk in self._iter_clean_chunks():
            self._consume_chunk(chunk)

        overview = self._build_overview()
        daily_metrics = self._build_date_metrics()
        hourly_metrics = self._build_hourly_metrics()
        item_metrics = self._build_item_metrics()
        online_user_snapshots = self._build_online_snapshots()
        user_segments = self._build_user_segments()
        decision_funnel_steps, funnel_insight = build_funnel_decision(overview)
        (
            decision_item_opportunities,
            decision_item_opportunity_examples,
            item_opportunity_insight,
        ) = build_item_opportunity_decision(item_metrics)
        decision_user_operations, user_operation_insight = build_user_operation_decision(user_segments)

        return AnalysisResult(
            source_file=self.csv_path.name,
            analysis_start=self.analysis_start.date(),
            analysis_end=self.analysis_end.date(),
            online_window_minutes=self.online_window_minutes,
            overview=overview,
            daily_metrics=daily_metrics,
            hourly_metrics=hourly_metrics,
            item_metrics=item_metrics,
            online_user_snapshots=online_user_snapshots,
            user_segments=user_segments,
            decision_funnel_steps=decision_funnel_steps,
            decision_item_opportunities=decision_item_opportunities,
            decision_item_opportunity_examples=decision_item_opportunity_examples,
            decision_user_operations=decision_user_operations,
            decision_insights=[funnel_insight, item_opportunity_insight, user_operation_insight],
        )

    def _iter_clean_chunks(self):
        chunk_iterator = pd.read_csv(
            self.csv_path,
            names=COLUMN_NAMES,
            header=None,
            chunksize=self.chunk_size,
        )

        for chunk in chunk_iterator:
            chunk = chunk.dropna(subset=["user_id", "item_id", "item_category_id", "behavior_type", "timestamp"])
            chunk = chunk[chunk["behavior_type"].isin(VALID_BEHAVIORS)]
            chunk = chunk[chunk["timestamp"] > 0]
            if chunk.empty:
                continue

            chunk["event_time"] = (
                pd.to_datetime(chunk["timestamp"], unit="s", utc=True)
                .dt.tz_convert("Asia/Shanghai")
                .dt.tz_localize(None)
            )
            chunk = chunk[
                (chunk["event_time"] >= self.analysis_start)
                & (chunk["event_time"] < self.analysis_end_exclusive)
            ]
            if chunk.empty:
                continue

            chunk["stat_date"] = chunk["event_time"].dt.date
            chunk["stat_hour"] = chunk["event_time"].dt.hour
            chunk["snapshot_time"] = chunk["event_time"].dt.floor("min")
            yield chunk

    def _consume_chunk(self, chunk: pd.DataFrame) -> None:
        self.total_events += int(len(chunk))

        behavior_counts = chunk["behavior_type"].value_counts().to_dict()
        for behavior_type, count in behavior_counts.items():
            self.overview.add_count(str(behavior_type), int(count))

        pv_users = chunk.loc[chunk["behavior_type"] == "pv", "user_id"].unique().tolist()
        buy_users = chunk.loc[chunk["behavior_type"] == "buy", "user_id"].unique().tolist()
        self.overview.pv_users.update(int(user_id) for user_id in pv_users)
        self.overview.buy_users.update(int(user_id) for user_id in buy_users)

        self._update_time_buckets(chunk, "stat_date", self.daily_buckets)
        self._update_time_buckets(chunk, "stat_hour", self.hourly_buckets)
        self._update_item_buckets(chunk)
        self._update_online_buckets(chunk)
        self._update_rfm_buckets(chunk)

    def _update_time_buckets(
        self,
        chunk: pd.DataFrame,
        key_column: str,
        target_buckets: defaultdict[Any, MetricAccumulator],
    ) -> None:
        counts = (
            chunk.groupby([key_column, "behavior_type"])
            .size()
            .reset_index(name="event_count")
        )
        for row in counts.itertuples(index=False):
            bucket = target_buckets[row[0]]
            bucket.add_count(str(row.behavior_type), int(row.event_count))

        pv_chunk = chunk[chunk["behavior_type"] == "pv"]
        if not pv_chunk.empty:
            for key, users in pv_chunk.groupby(key_column)["user_id"]:
                target_buckets[key].pv_users.update(int(user_id) for user_id in users.unique())

        buy_chunk = chunk[chunk["behavior_type"] == "buy"]
        if not buy_chunk.empty:
            for key, users in buy_chunk.groupby(key_column)["user_id"]:
                target_buckets[key].buy_users.update(int(user_id) for user_id in users.unique())

    def _update_item_buckets(self, chunk: pd.DataFrame) -> None:
        grouped = (
            chunk.groupby(["item_id", "item_category_id", "behavior_type"])
            .size()
            .reset_index(name="event_count")
        )
        for row in grouped.itertuples(index=False):
            item_id = int(row.item_id)
            item_category_id = int(row.item_category_id)
            accumulator = self.item_buckets.setdefault(
                item_id,
                ItemAccumulator(item_category_id=item_category_id),
            )
            accumulator.item_category_id = item_category_id
            accumulator.add_count(str(row.behavior_type), int(row.event_count))

        latest_times = chunk.groupby("item_id")["event_time"].max()
        for item_id, last_event_at in latest_times.items():
            accumulator = self.item_buckets.setdefault(
                int(item_id),
                ItemAccumulator(item_category_id=0),
            )
            last_event_at = pd.Timestamp(last_event_at).to_pydatetime()
            if accumulator.last_event_at is None or last_event_at > accumulator.last_event_at:
                accumulator.last_event_at = last_event_at

    def _update_online_buckets(self, chunk: pd.DataFrame) -> None:
        minute_groups = chunk.groupby("snapshot_time")["user_id"].unique()
        for snapshot_time, users in minute_groups.items():
            self.minute_users[pd.Timestamp(snapshot_time)].update(int(user_id) for user_id in users)

    def _update_rfm_buckets(self, chunk: pd.DataFrame) -> None:
        buy_chunk = chunk[chunk["behavior_type"] == "buy"]
        if buy_chunk.empty:
            return

        grouped = buy_chunk.groupby("user_id").agg(
            buy_count=("user_id", "size"),
            last_buy_at=("event_time", "max"),
        )
        for user_id, row in grouped.iterrows():
            accumulator = self.rfm_buckets.setdefault(int(user_id), RfmAccumulator())
            accumulator.buy_count += int(row["buy_count"])
            last_buy_at = pd.Timestamp(row["last_buy_at"]).to_pydatetime()
            if accumulator.last_buy_at is None or last_buy_at > accumulator.last_buy_at:
                accumulator.last_buy_at = last_buy_at

    def _build_overview(self) -> dict[str, Any]:
        uv_count = len(self.overview.pv_users)
        buy_user_count = len(self.overview.buy_users)
        return {
            "total_events": self.total_events,
            "total_pv": self.overview.pv_count,
            "total_uv": uv_count,
            "total_fav": self.overview.fav_count,
            "total_cart": self.overview.cart_count,
            "total_buy": self.overview.buy_count,
            "total_buy_users": buy_user_count,
            "avg_pv_per_user": round(self.overview.pv_count / uv_count, 2) if uv_count else 0.0,
            "avg_buy_per_user": round(self.overview.buy_count / uv_count, 2) if uv_count else 0.0,
            "payment_rate": round(buy_user_count / uv_count * 100, 2) if uv_count else 0.0,
        }

    def _build_date_metrics(self) -> list[dict[str, Any]]:
        return [
            {"stat_date": stat_date, **self._serialize_metric_bucket(bucket)}
            for stat_date, bucket in sorted(self.daily_buckets.items())
        ]

    def _build_hourly_metrics(self) -> list[dict[str, Any]]:
        metrics = []
        for stat_hour in range(24):
            bucket = self.hourly_buckets.get(stat_hour, MetricAccumulator())
            metrics.append({"stat_hour": stat_hour, **self._serialize_metric_bucket(bucket)})
        return metrics

    def _build_item_metrics(self) -> list[dict[str, Any]]:
        rows = []
        for item_id, bucket in self.item_buckets.items():
            rows.append(
                {
                    "item_id": item_id,
                    "item_category_id": bucket.item_category_id,
                    "total_events": bucket.total_events,
                    "total_pv": bucket.total_pv,
                    "total_fav": bucket.total_fav,
                    "total_cart": bucket.total_cart,
                    "total_buy": bucket.total_buy,
                    "last_event_at": bucket.last_event_at,
                }
            )
        rows.sort(key=lambda row: (-row["total_pv"], -row["total_buy"], row["item_id"]))
        return rows

    def _build_online_snapshots(self) -> list[dict[str, Any]]:
        if not self.minute_users:
            return []

        minute_range = pd.date_range(
            start=min(self.minute_users),
            end=max(self.minute_users),
            freq="min",
        )
        window_size = max(self.online_window_minutes, 1)
        active_users: Counter[int] = Counter()
        active_sets: deque[tuple[pd.Timestamp, set[int]]] = deque()
        rows: list[dict[str, Any]] = []

        for snapshot_time in minute_range:
            current_users = self.minute_users.get(snapshot_time, set())
            active_sets.append((snapshot_time, current_users))
            for user_id in current_users:
                active_users[user_id] += 1

            window_start = snapshot_time - pd.Timedelta(minutes=window_size - 1)
            while active_sets and active_sets[0][0] < window_start:
                _, expired_users = active_sets.popleft()
                for user_id in expired_users:
                    active_users[user_id] -= 1
                    if active_users[user_id] <= 0:
                        del active_users[user_id]

            rows.append(
                {
                    "snapshot_time": snapshot_time.to_pydatetime(),
                    "online_user_count": len(active_users),
                }
            )

        return rows

    def _build_user_segments(self) -> list[dict[str, Any]]:
        if not self.rfm_buckets:
            return []

        baseline = self.analysis_end_exclusive.to_pydatetime()
        records = []
        for user_id, bucket in self.rfm_buckets.items():
            if bucket.last_buy_at is None:
                continue
            records.append(
                {
                    "user_id": user_id,
                    "recency_days": (baseline - bucket.last_buy_at).days,
                    "frequency": bucket.buy_count,
                }
            )

        if not records:
            return []

        rfm = pd.DataFrame(records)
        recency_threshold = float(rfm["recency_days"].median())
        frequency_threshold = float(rfm["frequency"].median())

        rfm["result_r"] = np.where(rfm["recency_days"] <= recency_threshold, 2, 1)
        rfm["result_f"] = np.where(rfm["frequency"] >= frequency_threshold, 2, 1)
        rfm["result_m"] = 2
        rfm["score"] = rfm["result_r"] * 100 + rfm["result_f"] * 10 + rfm["result_m"]
        rfm["segment_name"] = rfm["score"].map(SEGMENT_LABELS)

        segments = (
            rfm.groupby("segment_name")
            .agg(
                user_count=("user_id", "count"),
                avg_recency_days=("recency_days", "mean"),
                avg_frequency=("frequency", "mean"),
            )
            .reset_index()
        )
        segments["avg_recency_days"] = segments["avg_recency_days"].round(2)
        segments["avg_frequency"] = segments["avg_frequency"].round(2)
        segments = segments.sort_values(["user_count", "segment_name"], ascending=[False, True])

        return segments.to_dict(orient="records")

    @staticmethod
    def _serialize_metric_bucket(bucket: MetricAccumulator) -> dict[str, Any]:
        uv_count = len(bucket.pv_users)
        buy_user_count = len(bucket.buy_users)
        return {
            "pv_count": bucket.pv_count,
            "uv_count": uv_count,
            "fav_count": bucket.fav_count,
            "cart_count": bucket.cart_count,
            "buy_count": bucket.buy_count,
            "buy_user_count": buy_user_count,
            "avg_pv_per_user": round(bucket.pv_count / uv_count, 2) if uv_count else 0.0,
            "avg_buy_per_user": round(bucket.buy_count / uv_count, 2) if uv_count else 0.0,
            "payment_rate": round(buy_user_count / uv_count * 100, 2) if uv_count else 0.0,
        }
