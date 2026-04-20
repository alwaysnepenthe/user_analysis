from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from .decision_support import (
    ITEM_OPPORTUNITY_ORDER,
    USER_OPERATION_ORDER,
    build_funnel_summary,
    build_item_opportunity_summary,
    build_placeholder_insight,
    build_user_operation_summary,
    normalize_funnel_step,
    normalize_item_opportunity,
    normalize_item_opportunity_example,
    normalize_user_operation,
    serialize_insight,
)
from .models import (
    DecisionFunnelStep,
    DecisionInsight,
    DecisionItemOpportunity,
    DecisionItemOpportunityExample,
    DecisionUserOperation,
)
from .service import AnalyticsQueryService


class DecisionDashboardService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.query_service = AnalyticsQueryService(session)

    def get_dashboard_decisions(self) -> dict[str, Any]:
        latest_run = self.query_service.get_latest_run()
        if latest_run is None:
            return self._build_empty_payload()

        insights = self._load_insights(latest_run.id)
        return {
            "funnel": self._build_funnel_payload(latest_run.id, insights),
            "item_opportunity": self._build_item_opportunity_payload(latest_run.id, insights),
            "user_operation": self._build_user_operation_payload(latest_run.id, insights),
        }

    def _build_funnel_payload(self, run_id: int, insights: dict[str, DecisionInsight]) -> dict[str, Any]:
        statement = (
            select(DecisionFunnelStep)
            .where(DecisionFunnelStep.run_id == run_id)
            .order_by(DecisionFunnelStep.step_order)
        )
        steps = [normalize_funnel_step(row) for row in self.session.scalars(statement).all()]
        return {
            "steps": steps,
            "summary": build_funnel_summary(steps),
            "insight": self._serialize_section_insight(insights, "funnel"),
        }

    def _build_item_opportunity_payload(
        self,
        run_id: int,
        insights: dict[str, DecisionInsight],
    ) -> dict[str, Any]:
        category_statement = (
            select(DecisionItemOpportunity)
            .where(DecisionItemOpportunity.run_id == run_id)
        )
        categories_by_key = {
            category["key"]: category
            for category in (
                normalize_item_opportunity(row)
                for row in self.session.scalars(category_statement).all()
            )
        }

        example_statement = (
            select(DecisionItemOpportunityExample)
            .where(DecisionItemOpportunityExample.run_id == run_id)
            .order_by(
                DecisionItemOpportunityExample.opportunity_key,
                DecisionItemOpportunityExample.rank,
            )
        )
        items_by_key: dict[str, list[dict[str, Any]]] = {}
        for row in self.session.scalars(example_statement).all():
            example = normalize_item_opportunity_example(row)
            items_by_key.setdefault(example["opportunity_key"], []).append(
                {
                    "item_id": example["item_id"],
                    "item_category_id": example["item_category_id"],
                    "pv_count": example["pv_count"],
                    "fav_count": example["fav_count"],
                    "cart_count": example["cart_count"],
                    "buy_count": example["buy_count"],
                    "conversion_rate": example["conversion_rate"],
                }
            )

        categories = []
        for key in ITEM_OPPORTUNITY_ORDER:
            category = categories_by_key.get(key)
            if category is None:
                continue
            categories.append(
                {
                    **category,
                    "items": items_by_key.get(key, []),
                }
            )

        total_item_count = sum(category["item_count"] for category in categories)
        for category in categories:
            category["item_share"] = round(category["item_count"] / total_item_count * 100, 2) if total_item_count else 0.0

        return {
            "categories": categories,
            "summary": build_item_opportunity_summary(categories),
            "insight": self._serialize_section_insight(insights, "item_opportunity"),
        }

    def _build_user_operation_payload(
        self,
        run_id: int,
        insights: dict[str, DecisionInsight],
    ) -> dict[str, Any]:
        statement = (
            select(DecisionUserOperation)
            .where(DecisionUserOperation.run_id == run_id)
        )
        groups_by_key = {
            group["key"]: group
            for group in (
                normalize_user_operation(row)
                for row in self.session.scalars(statement).all()
            )
        }

        groups = [
            groups_by_key[key]
            for key in USER_OPERATION_ORDER
            if key in groups_by_key
        ]
        return {
            "groups": groups,
            "summary": build_user_operation_summary(groups),
            "insight": self._serialize_section_insight(insights, "user_operation"),
        }

    def _load_insights(self, run_id: int) -> dict[str, DecisionInsight]:
        statement = select(DecisionInsight).where(DecisionInsight.run_id == run_id)
        return {
            row.section_key: row
            for row in self.session.scalars(statement).all()
        }

    @staticmethod
    def _serialize_section_insight(
        insights: dict[str, DecisionInsight],
        section_key: str,
    ) -> dict[str, Any]:
        return serialize_insight(insights.get(section_key) or build_placeholder_insight(section_key))

    @classmethod
    def _build_empty_payload(cls) -> dict[str, Any]:
        return {
            "funnel": {
                "steps": [],
                "summary": {},
                "insight": cls._serialize_section_insight({}, "funnel"),
            },
            "item_opportunity": {
                "categories": [],
                "summary": {},
                "insight": cls._serialize_section_insight({}, "item_opportunity"),
            },
            "user_operation": {
                "groups": [],
                "summary": {},
                "insight": cls._serialize_section_insight({}, "user_operation"),
            },
        }
