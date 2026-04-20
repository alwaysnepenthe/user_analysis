from __future__ import annotations

from typing import Any

import numpy as np


SEGMENT_LABELS = {
    222: "重要价值客户",
    122: "重要保持客户",
    212: "重要发展客户",
    112: "重要挽留客户",
}

FUNNEL_STEP_META = [
    {
        "key": "pv",
        "label": "浏览",
        "order": 1,
        "description": "商品或页面被看到的次数，是转化漏斗的入口流量。",
    },
    {
        "key": "fav",
        "label": "收藏",
        "order": 2,
        "description": "用户表达兴趣并愿意后续回看，说明内容或商品已经形成初步吸引。",
    },
    {
        "key": "cart",
        "label": "加购",
        "order": 3,
        "description": "用户开始进入购买考虑阶段，是离成交更近的高意向动作。",
    },
    {
        "key": "buy",
        "label": "购买",
        "order": 4,
        "description": "用户完成最终成交，是商家最核心的结果指标。",
    },
]

FUNNEL_ACTIONS = {
    ("pv", "fav"): "流量进入后收藏承接偏弱，优先优化主图、卖点文案和首屏优惠钩子，让用户更愿意留下兴趣信号。",
    ("fav", "cart"): "收藏到加购的转化最弱，建议补足价格理由、促销门槛和商品对比信息，推动兴趣向下单意向前进。",
    ("cart", "buy"): "加购到购买流失最大，建议优先做加购提醒、限时优惠、运费与支付链路优化，减少最后一步犹豫。",
}

ITEM_OPPORTUNITY_ORDER = ["hot", "potential", "low_conversion", "sleeping"]
ITEM_OPPORTUNITY_META = {
    "hot": {
        "label": "爆款",
        "color": "#2878ff",
        "description": "高流量且成交稳定，可继续放量。",
        "action_hint": "继续放量曝光，并把详情页、定价和促销打法复制到同类商品。",
    },
    "potential": {
        "label": "潜力款",
        "color": "#1e9f8a",
        "description": "兴趣和加购不差，离成交还差临门一脚。",
        "action_hint": "围绕收藏和加购用户做定向提醒、搭配购和限时刺激，把兴趣尽快转成订单。",
    },
    "low_conversion": {
        "label": "低转化款",
        "color": "#ef7d32",
        "description": "浏览不低，但成交承接明显偏弱。",
        "action_hint": "优先检查详情页说服力、价格竞争力和下单链路，把高流量先转成有效成交。",
    },
    "sleeping": {
        "label": "沉睡款",
        "color": "#314255",
        "description": "曝光和互动都低，暂时没有形成经营势能。",
        "action_hint": "减少低效流量浪费，优先重做主图标题或调整资源位，再决定是否继续投入。",
    },
}

USER_OPERATION_META = [
    {
        "key": "high_value",
        "label": "高价值",
        "color": "#2878ff",
        "score": 222,
        "priority": "高",
        "description": "最近买过且购买频次高，是最值得重点经营的人群。",
        "action_hint": "优先承接会员权益、新品优先购和高客单组合包，放大复购和口碑传播。",
    },
    {
        "key": "to_activate",
        "label": "待激活",
        "color": "#1e9f8a",
        "score": 212,
        "priority": "中高",
        "description": "最近有成交，但购买频次还不够高，适合继续养成熟客。",
        "action_hint": "围绕最近购买商品做关联推荐、满减券和二次购买提醒，把一次成交转成持续复购。",
    },
    {
        "key": "churn_risk",
        "label": "流失风险",
        "color": "#ef7d32",
        "score": 112,
        "priority": "高",
        "description": "最近购买间隔偏长且频次偏低，继续沉默的风险最大。",
        "action_hint": "优先做唤醒活动、低门槛优惠和老客回访，把有限预算集中在最容易被重新激活的人群。",
    },
    {
        "key": "repurchase_potential",
        "label": "复购潜力",
        "color": "#16b5d5",
        "score": 122,
        "priority": "中",
        "description": "历史购买频次高，但最近热度在回落，适合重点做召回。",
        "action_hint": "通过老客专属券、补货提醒和高关联商品推荐，把已经熟悉品牌的人群拉回购买节奏。",
    },
]
USER_OPERATION_ORDER = [meta["key"] for meta in USER_OPERATION_META]

INSIGHT_META = {
    "funnel": {
        "title": "转化漏斗分析",
        "focus": "把浏览、收藏、加购、购买放进同一条链路里，判断成交到底卡在哪一步。",
    },
    "item_opportunity": {
        "title": "商品机会分析",
        "focus": "把商品拆成爆款、潜力款、低转化款和沉睡款，帮助商家判断应该继续放量、先补转化，还是暂缓投入。",
    },
    "user_operation": {
        "title": "用户运营分析",
        "focus": "把 RFM 分群结果翻译成商家真正能执行的运营动作：重点维护谁、优先激活谁、先召回谁。",
    },
}

INSIGHT_SECTION_LABELS = (
    ("这部分在看什么", "focus"),
    ("当前数据说明", "observation"),
    ("商家可以怎么做", "action"),
)


def build_funnel_decision(
    overview: dict[str, Any] | None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    meta = INSIGHT_META["funnel"]
    if overview is None:
        return [], build_placeholder_insight("funnel")

    values = {
        "pv": int(overview.get("total_pv") or 0),
        "fav": int(overview.get("total_fav") or 0),
        "cart": int(overview.get("total_cart") or 0),
        "buy": int(overview.get("total_buy") or 0),
    }

    steps: list[dict[str, Any]] = []
    largest_gap: dict[str, Any] | None = None
    previous_key: str | None = None

    for step_meta in FUNNEL_STEP_META:
        key = step_meta["key"]
        value = values[key]
        previous_value = values[previous_key] if previous_key else value
        from_previous_rate = 100.0 if previous_key is None else _safe_divide(value, previous_value) * 100
        from_start_rate = _safe_divide(value, values["pv"]) * 100 if values["pv"] else 0.0
        dropoff_count = 0 if previous_key is None else max(previous_value - value, 0)

        step = {
            "step_key": key,
            "step_label": step_meta["label"],
            "step_order": step_meta["order"],
            "description": step_meta["description"],
            "value": value,
            "from_previous_rate": round(from_previous_rate, 2),
            "from_start_rate": round(from_start_rate, 2),
            "dropoff_count": dropoff_count,
        }
        steps.append(step)

        if previous_key is not None:
            gap = {
                "from_key": previous_key,
                "to_key": key,
                "from_label": next(item["label"] for item in FUNNEL_STEP_META if item["key"] == previous_key),
                "to_label": step_meta["label"],
                "step_rate": round(from_previous_rate, 2),
                "dropoff_count": dropoff_count,
            }
            if largest_gap is None or gap["step_rate"] < largest_gap["step_rate"]:
                largest_gap = gap

        previous_key = key

    largest_gap = largest_gap or {
        "from_key": "cart",
        "to_key": "buy",
        "from_label": "加购",
        "to_label": "购买",
        "step_rate": 0.0,
        "dropoff_count": 0,
    }

    action = FUNNEL_ACTIONS.get(
        (largest_gap["from_key"], largest_gap["to_key"]),
        "优先针对漏斗损耗最大的那一步做页面、价格和触达优化，把资源集中到最短板的位置。",
    )
    observation = (
        f"当前漏斗里浏览共 {format_number(values['pv'])} 次，最终购买为 {format_number(values['buy'])} 次，"
        f"整体浏览到购买转化约为 {format_percent(_safe_divide(values['buy'], values['pv']) * 100)}。"
        f"损耗最大的环节出现在“{largest_gap['from_label']} -> {largest_gap['to_label']}”，"
        f"单步转化率为 {format_percent(largest_gap['step_rate'])}，流失了 {format_number(largest_gap['dropoff_count'])} 次行为。"
    )

    return steps, build_insight_record(
        section_key="funnel",
        title=meta["title"],
        focus=meta["focus"],
        observation=observation,
        action=action,
    )


def build_item_opportunity_decision(
    item_metrics: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    meta = INSIGHT_META["item_opportunity"]
    if not item_metrics:
        return [], [], build_placeholder_insight("item_opportunity")

    thresholds = _build_item_thresholds(item_metrics)
    categories = {
        key: {
            "opportunity_key": key,
            "label": ITEM_OPPORTUNITY_META[key]["label"],
            "color": ITEM_OPPORTUNITY_META[key]["color"],
            "description": ITEM_OPPORTUNITY_META[key]["description"],
            "action_hint": ITEM_OPPORTUNITY_META[key]["action_hint"],
            "item_count": 0,
            "conversion_sum": 0.0,
            "examples": [],
        }
        for key in ITEM_OPPORTUNITY_ORDER
    }

    for row in item_metrics:
        pv_count = int(row.get("total_pv") or 0)
        fav_count = int(row.get("total_fav") or 0)
        cart_count = int(row.get("total_cart") or 0)
        buy_count = int(row.get("total_buy") or 0)
        intent_count = fav_count + cart_count
        conversion_rate = round(_safe_divide(buy_count, pv_count) * 100, 2) if pv_count else 0.0

        category_key = _classify_item(
            pv_count=pv_count,
            intent_count=intent_count,
            buy_count=buy_count,
            conversion_rate=conversion_rate,
            thresholds=thresholds,
        )
        category = categories[category_key]
        category["item_count"] += 1
        category["conversion_sum"] += conversion_rate

        example = {
            "item_id": int(row.get("item_id") or 0),
            "item_category_id": int(row.get("item_category_id") or 0),
            "pv_count": pv_count,
            "fav_count": fav_count,
            "cart_count": cart_count,
            "buy_count": buy_count,
            "conversion_rate": conversion_rate,
        }
        category["examples"].append((_item_example_sort_key(category_key, example), example))
        category["examples"].sort(key=lambda item: item[0])
        if len(category["examples"]) > 3:
            category["examples"] = category["examples"][:3]

    category_rows: list[dict[str, Any]] = []
    example_rows: list[dict[str, Any]] = []
    for key in ITEM_OPPORTUNITY_ORDER:
        category = categories[key]
        item_count = int(category["item_count"])
        avg_conversion_rate = round(category["conversion_sum"] / item_count, 2) if item_count else 0.0
        category_rows.append(
            {
                "opportunity_key": key,
                "label": category["label"],
                "color": category["color"],
                "description": category["description"],
                "action_hint": category["action_hint"],
                "item_count": item_count,
                "avg_conversion_rate": avg_conversion_rate,
            }
        )
        for rank, (_, example) in enumerate(category["examples"], start=1):
            example_rows.append(
                {
                    "opportunity_key": key,
                    "rank": rank,
                    **example,
                }
            )

    dominant_group = max(category_rows, key=lambda group: group["item_count"])
    hot_group = next(group for group in category_rows if group["opportunity_key"] == "hot")
    potential_group = next(group for group in category_rows if group["opportunity_key"] == "potential")
    low_group = next(group for group in category_rows if group["opportunity_key"] == "low_conversion")
    hot_example = next((row for row in example_rows if row["opportunity_key"] == "hot"), None)
    low_example = next((row for row in example_rows if row["opportunity_key"] == "low_conversion"), None)

    if low_group["item_count"] >= max(potential_group["item_count"], hot_group["item_count"]):
        action = "优先处理高流量低转化商品，先把详情页和下单链路承接补齐，再继续扩大流量投入。"
    elif potential_group["item_count"] > hot_group["item_count"]:
        action = "当前更适合围绕潜力款做定向加购提醒和活动催化，把已有兴趣尽快转成订单。"
    else:
        action = "当前头部爆款已经形成势能，可继续放量，同时把爆款打法拆解复制到同类商品。"

    observation_parts = [
        f"当前商品池中数量最多的是“{dominant_group['label']}”，共有 {format_number(dominant_group['item_count'])} 个商品。"
    ]
    if hot_example is not None:
        observation_parts.append(
            f"代表性的爆款商品是 {format_number(hot_example['item_id'])}，转化率达到 {format_percent(hot_example['conversion_rate'])}。"
        )
    if low_example is not None:
        observation_parts.append(
            f"代表性的低转化商品是 {format_number(low_example['item_id'])}，浏览 {format_number(low_example['pv_count'])} 次但转化率仅 {format_percent(low_example['conversion_rate'])}。"
        )

    return category_rows, example_rows, build_insight_record(
        section_key="item_opportunity",
        title=meta["title"],
        focus=meta["focus"],
        observation="".join(observation_parts),
        action=action,
    )


def build_user_operation_decision(
    user_segments: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    meta = INSIGHT_META["user_operation"]
    if not user_segments:
        return [], build_placeholder_insight("user_operation")

    row_by_segment = {str(row.get("segment_name") or ""): row for row in user_segments}
    total_users = sum(int(row.get("user_count") or 0) for row in user_segments)
    if total_users <= 0:
        return [], build_placeholder_insight("user_operation")

    groups: list[dict[str, Any]] = []
    for operation_meta in USER_OPERATION_META:
        segment_name = SEGMENT_LABELS.get(operation_meta["score"], "")
        row = row_by_segment.get(segment_name, {})
        user_count = int(row.get("user_count") or 0)
        groups.append(
            {
                "operation_key": operation_meta["key"],
                "label": operation_meta["label"],
                "color": operation_meta["color"],
                "priority": operation_meta["priority"],
                "description": operation_meta["description"],
                "action_hint": operation_meta["action_hint"],
                "source_segment_name": segment_name,
                "user_count": user_count,
                "user_share": round(_safe_divide(user_count, total_users) * 100, 2),
                "avg_recency_days": round(float(row.get("avg_recency_days") or 0.0), 2),
                "avg_frequency": round(float(row.get("avg_frequency") or 0.0), 2),
            }
        )

    dominant_group = max(groups, key=lambda group: group["user_count"])
    if dominant_group["user_count"] <= 0:
        return [], build_placeholder_insight("user_operation")

    churn_group = next(group for group in groups if group["operation_key"] == "churn_risk")
    activate_group = next(group for group in groups if group["operation_key"] == "to_activate")
    high_value_group = next(group for group in groups if group["operation_key"] == "high_value")

    if churn_group["user_share"] >= max(activate_group["user_share"], high_value_group["user_share"]):
        action = "优先把预算放在流失风险人群的召回上，避免老客继续沉默，同时用小额激励先拉回一次购买。"
    elif activate_group["user_share"] > high_value_group["user_share"]:
        action = "当前更适合把待激活人群往第二次购买推进，通过搭配购、补货提醒和专属券加速养成熟客。"
    else:
        action = "高价值人群规模已经可观，建议优先做会员分层、新品优先购和复购激励，放大长期价值。"

    observation = (
        f"当前用户运营池里占比最高的是“{dominant_group['label']}”，共有 {format_number(dominant_group['user_count'])} 人，"
        f"约占全部分群用户的 {format_percent(dominant_group['user_share'])}。"
        f"其中流失风险人群占比 {format_percent(churn_group['user_share'])}，"
        f"高价值人群占比 {format_percent(high_value_group['user_share'])}，"
        "可以据此判断当前更应该保留老客、拉动二次购买，还是优先做召回。"
    )

    return groups, build_insight_record(
        section_key="user_operation",
        title=meta["title"],
        focus=meta["focus"],
        observation=observation,
        action=action,
    )


def build_funnel_summary(steps: list[dict[str, Any]]) -> dict[str, Any]:
    if not steps:
        return {}

    normalized_steps = [normalize_funnel_step(step) for step in steps]
    largest_gap: dict[str, Any] | None = None
    for step in normalized_steps[1:]:
        gap = {
            "from_key": normalized_steps[step["step_order"] - 2]["key"],
            "to_key": step["key"],
            "from_label": normalized_steps[step["step_order"] - 2]["label"],
            "to_label": step["label"],
            "step_rate": step["from_previous_rate"],
            "dropoff_count": step["dropoff_count"],
        }
        if largest_gap is None or gap["step_rate"] < largest_gap["step_rate"]:
            largest_gap = gap

    steps_by_key = {step["key"]: step for step in normalized_steps}
    return {
        "overall_buy_rate": steps_by_key.get("buy", {}).get("from_start_rate", 0.0),
        "interest_rate": steps_by_key.get("fav", {}).get("from_start_rate", 0.0),
        "cart_to_buy_rate": steps_by_key.get("buy", {}).get("from_previous_rate", 0.0),
        "largest_gap": largest_gap,
    }


def build_item_opportunity_summary(categories: list[dict[str, Any]]) -> dict[str, Any]:
    if not categories:
        return {}

    normalized_categories = [normalize_item_opportunity(category) for category in categories]
    dominant = max(normalized_categories, key=lambda category: category["item_count"])
    return {
        "dominant_category_key": dominant["key"],
        "dominant_category_label": dominant["label"],
    }


def build_user_operation_summary(groups: list[dict[str, Any]]) -> dict[str, Any]:
    if not groups:
        return {}

    normalized_groups = [normalize_user_operation(group) for group in groups]
    dominant = max(normalized_groups, key=lambda group: group["user_count"])
    return {
        "dominant_group_key": dominant["key"],
        "dominant_group_label": dominant["label"],
    }


def build_placeholder_insight(section_key: str) -> dict[str, Any]:
    meta = INSIGHT_META[section_key]
    return build_insight_record(
        section_key=section_key,
        title=meta["title"],
        focus=meta["focus"],
        observation="当前还没有足够的分析结果，等分析任务完成后，这里会自动结合实际指标给出决策解读。",
        action="可以先确认数据处理任务是否已经跑完，待最新结果入库后再查看这一模块的经营建议。",
    )


def build_insight_record(
    section_key: str,
    title: str,
    focus: str,
    observation: str,
    action: str,
) -> dict[str, Any]:
    return {
        "section_key": section_key,
        "title": title,
        "focus": focus,
        "observation": observation,
        "action": action,
    }


def serialize_insight(insight: Any) -> dict[str, Any]:
    record = insight or build_placeholder_insight("funnel")
    return {
        "title": _read_field(record, "title"),
        "sections": [
            {"label": label, "text": _read_field(record, key)}
            for label, key in INSIGHT_SECTION_LABELS
        ],
    }


def normalize_funnel_step(step: Any) -> dict[str, Any]:
    return {
        "key": _read_first(step, "key", "step_key"),
        "label": _read_first(step, "label", "step_label"),
        "description": _read_field(step, "description"),
        "value": int(_read_field(step, "value") or 0),
        "from_previous_rate": round(float(_read_field(step, "from_previous_rate") or 0.0), 2),
        "from_start_rate": round(float(_read_field(step, "from_start_rate") or 0.0), 2),
        "dropoff_count": int(_read_field(step, "dropoff_count") or 0),
        "step_order": int(_read_field(step, "step_order") or 0),
    }


def normalize_item_opportunity(category: Any) -> dict[str, Any]:
    return {
        "key": _read_first(category, "key", "opportunity_key"),
        "label": _read_field(category, "label"),
        "color": _read_field(category, "color"),
        "description": _read_field(category, "description"),
        "action_hint": _read_field(category, "action_hint"),
        "item_count": int(_read_field(category, "item_count") or 0),
        "avg_conversion_rate": round(float(_read_field(category, "avg_conversion_rate") or 0.0), 2),
    }


def normalize_item_opportunity_example(example: Any) -> dict[str, Any]:
    return {
        "opportunity_key": _read_first(example, "opportunity_key", "key"),
        "rank": int(_read_field(example, "rank") or 0),
        "item_id": int(_read_field(example, "item_id") or 0),
        "item_category_id": int(_read_field(example, "item_category_id") or 0),
        "pv_count": int(_read_field(example, "pv_count") or 0),
        "fav_count": int(_read_field(example, "fav_count") or 0),
        "cart_count": int(_read_field(example, "cart_count") or 0),
        "buy_count": int(_read_field(example, "buy_count") or 0),
        "conversion_rate": round(float(_read_field(example, "conversion_rate") or 0.0), 2),
    }


def normalize_user_operation(group: Any) -> dict[str, Any]:
    return {
        "key": _read_first(group, "key", "operation_key"),
        "label": _read_field(group, "label"),
        "color": _read_field(group, "color"),
        "priority": _read_field(group, "priority"),
        "description": _read_field(group, "description"),
        "action_hint": _read_field(group, "action_hint"),
        "source_segment_name": _read_field(group, "source_segment_name"),
        "user_count": int(_read_field(group, "user_count") or 0),
        "user_share": round(float(_read_field(group, "user_share") or 0.0), 2),
        "avg_recency_days": round(float(_read_field(group, "avg_recency_days") or 0.0), 2),
        "avg_frequency": round(float(_read_field(group, "avg_frequency") or 0.0), 2),
    }


def format_number(value: Any) -> str:
    return f"{int(round(float(value or 0))):,}"


def format_percent(value: Any) -> str:
    return f"{float(value or 0.0):.2f}%"


def _build_item_thresholds(item_metrics: list[dict[str, Any]]) -> dict[str, float]:
    count = len(item_metrics)
    pv_values = np.fromiter((float(row.get("total_pv") or 0) for row in item_metrics), dtype=float, count=count)
    buy_values = np.fromiter((float(row.get("total_buy") or 0) for row in item_metrics), dtype=float, count=count)
    intent_values = np.fromiter(
        (float((row.get("total_fav") or 0) + (row.get("total_cart") or 0)) for row in item_metrics),
        dtype=float,
        count=count,
    )
    conversion_values = np.fromiter(
        (
            _safe_divide(float(row.get("total_buy") or 0), float(row.get("total_pv") or 0)) * 100
            if float(row.get("total_pv") or 0) > 0
            else 0.0
            for row in item_metrics
        ),
        dtype=float,
        count=count,
    )

    return {
        "pv_p75": max(1.0, float(np.percentile(pv_values, 75))),
        "pv_p35": max(0.0, float(np.percentile(pv_values, 35))),
        "buy_p60": max(1.0, float(np.percentile(buy_values, 60))),
        "buy_p35": max(0.0, float(np.percentile(buy_values, 35))),
        "intent_p75": max(1.0, float(np.percentile(intent_values, 75))),
        "intent_p50": max(0.0, float(np.percentile(intent_values, 50))),
        "intent_p35": max(0.0, float(np.percentile(intent_values, 35))),
        "conversion_p75": max(0.0, float(np.percentile(conversion_values, 75))),
        "conversion_p35": max(0.0, float(np.percentile(conversion_values, 35))),
    }


def _classify_item(
    pv_count: int,
    intent_count: int,
    buy_count: int,
    conversion_rate: float,
    thresholds: dict[str, float],
) -> str:
    if (
        pv_count >= thresholds["pv_p75"]
        and buy_count >= thresholds["buy_p60"]
        and conversion_rate >= max(thresholds["conversion_p35"], 0.1)
    ):
        return "hot"

    if (
        pv_count >= thresholds["pv_p75"]
        and intent_count >= max(thresholds["intent_p50"], 1.0)
        and conversion_rate <= thresholds["conversion_p35"]
    ):
        return "low_conversion"

    if (
        intent_count >= max(thresholds["intent_p75"], 1.0)
        and pv_count >= max(thresholds["pv_p35"], 1.0)
        and buy_count < max(thresholds["buy_p60"], 1.0)
    ):
        return "potential"

    if (
        pv_count <= max(3.0, thresholds["pv_p35"])
        and intent_count <= max(1.0, thresholds["intent_p35"])
        and buy_count <= max(1.0, thresholds["buy_p35"])
    ):
        return "sleeping"

    if buy_count > 0 and (
        conversion_rate >= max(thresholds["conversion_p75"], thresholds["conversion_p35"])
        or buy_count >= thresholds["buy_p60"]
    ):
        return "hot"

    if intent_count >= max(thresholds["intent_p50"], 1.0):
        return "potential"

    if pv_count >= max(thresholds["pv_p35"], 1.0):
        return "low_conversion"

    return "sleeping"


def _item_example_sort_key(category_key: str, example: dict[str, Any]) -> tuple[Any, ...]:
    intent_count = int(example["fav_count"]) + int(example["cart_count"])
    if category_key == "hot":
        return (-int(example["buy_count"]), -int(example["pv_count"]), -intent_count, int(example["item_id"]))
    if category_key == "potential":
        return (-intent_count, -int(example["cart_count"]), -int(example["buy_count"]), -int(example["pv_count"]), int(example["item_id"]))
    return (-int(example["pv_count"]), -intent_count, -int(example["buy_count"]), int(example["item_id"]))


def _read_field(source: Any, field_name: str) -> Any:
    if isinstance(source, dict):
        return source.get(field_name)
    return getattr(source, field_name, None)


def _read_first(source: Any, *field_names: str) -> Any:
    for field_name in field_names:
        value = _read_field(source, field_name)
        if value is not None:
            return value
    return None


def _safe_divide(numerator: float, denominator: float) -> float:
    if denominator <= 0:
        return 0.0
    return numerator / denominator
