from __future__ import annotations

from statistics import mean
from typing import Any

from sqlalchemy.orm import Session

from .analytics import SEGMENT_LABELS
from .service import AnalyticsQueryService


BEHAVIOR_LABELS = {
    "pv": "浏览量",
    "fav": "收藏量",
    "cart": "加购量",
    "buy": "购买量",
}

SEGMENT_DETAILS = {
    222: {
        "definition": "最近购买时间近且购买频次高，是当前最值得重点维护的高价值用户。",
        "business_meaning": "这类用户对商品认可度高，适合承接会员权益、新品优先和复购激励。",
        "suggestion": "优先向这类用户投放会员权益、上新提醒和高客单组合包，重点做复购和口碑放大。",
    },
    122: {
        "definition": "历史购买频次高，但最近一段时间购买热度有所回落。",
        "business_meaning": "这类用户曾经贡献稳定成交，适合做唤回和重点关怀。",
        "suggestion": "建议用老客召回券、专属提醒和高关联商品推荐，尽快把高频老客重新拉回购买节奏。",
    },
    212: {
        "definition": "最近还有购买行为，但整体购买频次还不够高，具备继续成长空间。",
        "business_meaning": "这类用户对平台还保持兴趣，适合用连带购和二次转化策略提升频次。",
        "suggestion": "可围绕最近购买商品做搭配推荐、满减和二次购买提醒，把一次性成交转成持续复购。",
    },
    112: {
        "definition": "最近购买时间较远且购买频次偏低，是当前流失风险较高的人群。",
        "business_meaning": "这类用户更需要低门槛触达和唤醒策略，避免继续沉默。",
        "suggestion": "优先做唤醒活动、低门槛优惠和重点回访，把资源集中在最容易被重新激活的商品上。",
    },
}

SEGMENT_DETAILS_BY_NAME = {
    SEGMENT_LABELS[score]: {"score": score, **detail}
    for score, detail in SEGMENT_DETAILS.items()
    if score in SEGMENT_LABELS
}


def build_glossary_terms() -> list[dict[str, str]]:
    base_terms = [
        {
            "key": "pv",
            "label": "PV",
            "definition": "Page View，表示页面或商品被浏览的次数。",
            "business_meaning": "用来衡量流量规模和内容曝光热度，是分析流量表现的基础指标。",
        },
        {
            "key": "uv",
            "label": "UV",
            "definition": "Unique Visitor，表示去重后的独立访客数量。",
            "business_meaning": "用来衡量触达了多少真实用户，适合和浏览量一起判断流量质量。",
        },
        {
            "key": "payment_rate",
            "label": "访客支付转化率",
            "definition": "支付用户数 / 独立访客数 × 100%，表示独立访客中最终完成购买的比例。",
            "business_meaning": "它直接反映从流量到成交的转化效率，是判断经营承接能力的关键指标。",
        },
        {
            "key": "avg_pv_per_user",
            "label": "人均浏览次数",
            "definition": "总浏览次数 / 独立访客数，表示每位访客平均浏览了多少次。",
            "business_meaning": "可以辅助判断用户浏览深度和页面内容是否具备持续吸引力。",
        },
        {
            "key": "avg_buy_per_user",
            "label": "人均购买次数",
            "definition": "总购买次数 / 独立访客数，表示每位访客平均产生了多少次购买行为。",
            "business_meaning": "可以帮助商家观察流量整体成交效率，以及复购行为是否开始形成。",
        },
        {
            "key": "online_user_count",
            "label": "在线用户",
            "definition": "在设定时间窗内发生过行为的去重用户数量，用来估计当前活跃规模。",
            "business_meaning": "适合辅助判断活跃峰值、运力安排和营销动作的实时承接压力。",
        },
        {
            "key": "rfm",
            "label": "RFM 分群",
            "definition": "根据最近购买时间 Recency 和购买频次 Frequency 对用户做分层，用于识别不同经营价值的人群。",
            "business_meaning": "它能帮助商家把同一套运营动作改成差异化触达，提高资源投入的针对性。",
        },
        {
            "key": "recency",
            "label": "Recency",
            "definition": "最近一次购买距分析截止日的天数，数值越小代表最近购买越近。",
            "business_meaning": "它用于判断用户是否还处于活跃购买状态，是流失预警的重要依据。",
        },
        {
            "key": "frequency",
            "label": "Frequency",
            "definition": "分析期内发生购买的次数，数值越大代表购买越频繁。",
            "business_meaning": "它用于识别用户复购习惯和忠诚度，是判断成长潜力的重要维度。",
        },
    ]

    segment_terms = [
        {
            "key": f"segment_{detail['score']}",
            "label": label,
            "definition": detail["definition"],
            "business_meaning": detail["business_meaning"],
        }
        for label, detail in SEGMENT_DETAILS_BY_NAME.items()
    ]

    return [*base_terms, *segment_terms]


class AnalyticsExplanationService:
    def __init__(self, session: Session) -> None:
        self.query_service = AnalyticsQueryService(session)

    def get_dashboard_insights(
        self,
        behavior_type: str = "pv",
        limit: int = 10,
    ) -> dict[str, dict[str, Any]]:
        behavior_type = behavior_type.lower()
        return {
            "overview": self._build_overview_insight(self.query_service.get_overview()),
            "daily": self._build_daily_insight(self.query_service.get_daily_metrics()),
            "daily_conversion": self._build_daily_conversion_insight(
                self.query_service.get_daily_metrics()
            ),
            "hourly": self._build_hourly_insight(self.query_service.get_hourly_metrics()),
            "online": self._build_online_insight(self.query_service.get_online_timeline(limit=240)),
            "segments": self._build_segment_insight(self.query_service.get_user_segments()),
            "ranking": self._build_ranking_insight(
                self.query_service.get_top_items(behavior_type=behavior_type, limit=limit),
                behavior_type=behavior_type,
                limit=limit,
            ),
        }

    @staticmethod
    def _build_insight(title: str, focus: str, observation: str, action: str) -> dict[str, Any]:
        return {
            "title": title,
            "sections": [
                {"label": "这部分在看什么", "text": focus},
                {"label": "当前数据说明", "text": observation},
                {"label": "商家可以怎么做", "text": action},
            ],
        }

    @classmethod
    def _build_placeholder_insight(cls, title: str, focus: str) -> dict[str, Any]:
        return cls._build_insight(
            title=title,
            focus=focus,
            observation="数据准备好后，这里会结合当前图表中的实际数值自动生成经营解读。",
            action="当前可先确认分析任务是否已经完成，待最新结果入库后再查看对应建议。",
        )

    @classmethod
    def _build_overview_insight(cls, overview: dict[str, Any] | None) -> dict[str, Any]:
        focus = "总览区用于快速判断当前流量规模、成交效率和用户浏览深度，是进入详细图表前的经营全景。"
        if overview is None:
            return cls._build_placeholder_insight("核心指标解读", focus)

        payment_rate = float(overview["payment_rate"])
        total_pv = int(overview["total_pv"])
        total_uv = int(overview["total_uv"])
        total_buy = int(overview["total_buy"])
        total_cart = int(overview["total_cart"])
        total_buy_users = int(overview["total_buy_users"])
        avg_pv = float(overview["avg_pv_per_user"])
        avg_buy = float(overview["avg_buy_per_user"])

        observation = (
            f"当前分析期累计浏览 {cls._format_number(total_pv)} 次，覆盖 {cls._format_number(total_uv)} 位访客，"
            f"产生 {cls._format_number(total_buy)} 次购买行为，支付用户数为 {cls._format_number(total_buy_users)}。"
            f"当前访客支付转化率为 {cls._format_percent(payment_rate)}，人均浏览 {cls._format_decimal(avg_pv)} 次，"
            f"人均购买 {cls._format_decimal(avg_buy)} 次。"
        )

        if payment_rate < 2:
            action = (
                "当前更像“有流量但成交承接偏弱”的状态，建议先检查商品详情页、价格力、优惠触达和支付链路，"
                "再把投放预算集中到高转化商品上。"
            )
        elif total_cart > max(total_buy * 2, 1):
            action = (
                "加购行为明显高于购买行为，说明高意向用户还在犹豫。建议优先做加购提醒、限时优惠和客服答疑，"
                "把临门一脚的转化缺口补上。"
            )
        else:
            action = (
                "整体转化基础已经具备，可以把更多资源集中到高转化时段和高表现商品上，优先复制当前有效的承接策略。"
            )

        return cls._build_insight("核心指标解读", focus, observation, action)

    @classmethod
    def _build_daily_insight(cls, rows: list[dict[str, Any]]) -> dict[str, Any]:
        focus = "每日规模趋势主要看浏览、访客和购买次数的变化节奏，用来判断流量规模和成交规模是否同步增长。"
        if not rows:
            return cls._build_placeholder_insight("每日规模趋势解析", focus)

        peak_pv = max(rows, key=lambda row: row["pv_count"])
        peak_uv = max(rows, key=lambda row: row["uv_count"])
        peak_buy = max(rows, key=lambda row: row["buy_count"])
        recent_rows, previous_rows = cls._split_recent_rows(rows)

        trend_fragment = ""
        if recent_rows and previous_rows:
            recent_pv = mean(float(row["pv_count"]) for row in recent_rows)
            previous_pv = mean(float(row["pv_count"]) for row in previous_rows)
            recent_buy = mean(float(row["buy_count"]) for row in recent_rows)
            previous_buy = mean(float(row["buy_count"]) for row in previous_rows)
            trend_fragment = (
                f"最近 {len(recent_rows)} 天日均浏览较前一阶段{cls._describe_change(recent_pv, previous_pv)}，"
                f"日均购买次数{cls._describe_change(recent_buy, previous_buy)}。"
            )

        misaligned = peak_pv["stat_date"] != peak_buy["stat_date"]
        observation_parts = [
            f"浏览峰值出现在 {cls._format_date(peak_pv['stat_date'])}，达到 {cls._format_number(peak_pv['pv_count'])}；",
            f"访客峰值出现在 {cls._format_date(peak_uv['stat_date'])}，达到 {cls._format_number(peak_uv['uv_count'])}；",
            f"购买峰值出现在 {cls._format_date(peak_buy['stat_date'])}，达到 {cls._format_number(peak_buy['buy_count'])}；",
        ]
        if trend_fragment:
            observation_parts.append(trend_fragment)
        if misaligned:
            observation_parts.append("流量峰值日和购买峰值日没有重合，说明高流量并不一定直接带来最高购买规模。")
        observation = "".join(observation_parts)

        peak_pv_buy_ratio = cls._safe_ratio(float(peak_pv["buy_count"]), float(peak_pv["pv_count"]))
        peak_buy_ratio = cls._safe_ratio(float(peak_buy["buy_count"]), float(peak_buy["pv_count"]))
        if peak_pv_buy_ratio < peak_buy_ratio * 0.85:
            action = (
                f"{cls._format_date(peak_pv['stat_date'])} 的流量规模虽然最高，但购买承接弱于购买峰值日，"
                "建议优先复盘当天的投放质量、落地页承接和主推商品匹配度。"
            )
        elif recent_rows and previous_rows:
            recent_buy = mean(float(row["buy_count"]) for row in recent_rows)
            previous_buy = mean(float(row["buy_count"]) for row in previous_rows)
            if recent_buy < previous_buy * 0.9:
                action = "最近阶段购买规模在走弱，建议先检查主推商品表现、活动吸引力和流量结构，再决定是否继续放大量。"
            else:
                action = (
                    f"可重点复用 {cls._format_date(peak_buy['stat_date'])} 附近的商品组合和活动承接方式，"
                    "把更多流量引到购买规模更稳定的页面和商品上。"
                )
        else:
            action = "先结合峰值日期复盘活动、价格和主推商品，确认哪些动作真正带动了流量与购买规模同步上升。"

        return cls._build_insight("每日规模趋势解析", focus, observation, action)

    @classmethod
    def _build_daily_conversion_insight(cls, rows: list[dict[str, Any]]) -> dict[str, Any]:
        focus = "每日转化效率主要看独立访客数、支付用户数和访客支付转化率，用来判断实际成交效率是否被流量有效承接。"
        if not rows:
            return cls._build_placeholder_insight("每日转化效率解析", focus)

        peak_uv = max(rows, key=lambda row: row["uv_count"])
        peak_buy_users = max(rows, key=lambda row: row["buy_user_count"])
        peak_payment = max(rows, key=lambda row: row["payment_rate"])
        avg_payment = mean(float(row["payment_rate"]) for row in rows if row["uv_count"])
        recent_rows, previous_rows = cls._split_recent_rows(rows)

        trend_fragment = ""
        if recent_rows and previous_rows:
            recent_buy_users = mean(float(row["buy_user_count"]) for row in recent_rows)
            previous_buy_users = mean(float(row["buy_user_count"]) for row in previous_rows)
            recent_payment = mean(float(row["payment_rate"]) for row in recent_rows)
            previous_payment = mean(float(row["payment_rate"]) for row in previous_rows)
            trend_fragment = (
                f"最近 {len(recent_rows)} 天日均支付用户数较前一阶段{cls._describe_change(recent_buy_users, previous_buy_users)}，"
                f"访客支付转化率{cls._describe_change(recent_payment, previous_payment)}。"
            )

        observation = (
            f"独立访客峰值出现在 {cls._format_date(peak_uv['stat_date'])}，达到 {cls._format_number(peak_uv['uv_count'])}；"
            f"支付用户数峰值出现在 {cls._format_date(peak_buy_users['stat_date'])}，达到 {cls._format_number(peak_buy_users['buy_user_count'])}；"
            f"访客支付转化率最高的是 {cls._format_date(peak_payment['stat_date'])}，为 {cls._format_percent(peak_payment['payment_rate'])}。"
            f"这里的转化率口径是支付用户数除以独立访客数，不是购买次数除以浏览次数。"
            f"{trend_fragment}"
        )

        if float(peak_buy_users["payment_rate"]) < avg_payment * 0.85:
            action = (
                f"{cls._format_date(peak_buy_users['stat_date'])} 的支付用户数虽然最多，但访客支付转化率低于整体常态，"
                "建议优先检查当日流量质量、商品信任信息和优惠触达是否匹配。"
            )
        elif recent_rows and previous_rows:
            recent_payment = mean(float(row["payment_rate"]) for row in recent_rows)
            previous_payment = mean(float(row["payment_rate"]) for row in previous_rows)
            if recent_payment < previous_payment * 0.9:
                action = "最近阶段访客支付转化率在走弱，建议优先检查详情页承接、价格竞争力和支付链路，再决定是否继续放大量。"
            else:
                action = (
                    f"可重点复用 {cls._format_date(peak_payment['stat_date'])} 附近的承接策略，把更多流量导向转化效率更稳定的商品和页面。"
                )
        else:
            action = "先对比支付用户数峰值日和转化率峰值日，确认是流量规模带来的成交提升，还是页面承接效率在起作用。"

        return cls._build_insight("每日转化效率解析", focus, observation, action)

    @classmethod
    def _build_hourly_insight(cls, rows: list[dict[str, Any]]) -> dict[str, Any]:
        focus = "小时趋势图用于识别一天中访问高峰、购买高峰和支付用户高峰，帮助安排投放、客服和活动节奏。"
        if not rows:
            return cls._build_placeholder_insight("小时趋势解析", focus)

        peak_pv = max(rows, key=lambda row: row["pv_count"])
        peak_buy = max(rows, key=lambda row: row["buy_count"])
        peak_buy_users = max(rows, key=lambda row: row["buy_user_count"])
        hour_gap = cls._hour_gap(int(peak_pv["stat_hour"]), int(peak_buy_users["stat_hour"]))

        observation = (
            f"访问高峰出现在 {cls._format_hour(peak_pv['stat_hour'])}，浏览量为 {cls._format_number(peak_pv['pv_count'])}；"
            f"购买高峰出现在 {cls._format_hour(peak_buy['stat_hour'])}，购买量为 {cls._format_number(peak_buy['buy_count'])}；"
            f"支付用户高峰出现在 {cls._format_hour(peak_buy_users['stat_hour'])}，支付用户数为 {cls._format_number(peak_buy_users['buy_user_count'])}。"
        )
        if hour_gap >= 2:
            observation += " 流量高峰和支付用户高峰存在明显错位，说明用户进入高峰和最终成交高峰不是同一时段。"

        if hour_gap >= 2:
            action = (
                f"建议把客服排班、优惠触达和重点商品曝光前置到 {cls._format_hour(peak_pv['stat_hour'])} 前后 1 到 2 小时，"
                "缩短从浏览到下单的等待时间。"
            )
        elif float(peak_pv["buy_user_count"]) < float(peak_buy_users["buy_user_count"]) * 0.85:
            action = (
                f"{cls._format_hour(peak_pv['stat_hour'])} 的流量很高但支付用户承接偏弱，可重点检查该时段的流量质量、活动匹配度和页面承接效率。"
            )
        else:
            action = (
                f"当前 {cls._format_hour(peak_buy_users['stat_hour'])} 附近的成交承接最好，可优先把限时促销、直播导购和客服资源集中在该时段。"
            )

        return cls._build_insight("小时趋势解析", focus, observation, action)

    @classmethod
    def _build_online_insight(cls, rows: list[dict[str, Any]]) -> dict[str, Any]:
        focus = "在线用户趋势用于观察活跃规模在时间轴上的高低变化，帮助判断页面承接压力和短时运营节奏。"
        if not rows:
            return cls._build_placeholder_insight("在线活跃解析", focus)

        peak = max(rows, key=lambda row: row["online_user_count"])
        latest = rows[-1]
        avg_online = mean(float(row["online_user_count"]) for row in rows)
        latest_online = float(latest["online_user_count"])

        observation = (
            f"最近这段时间里，在线用户峰值出现在 {cls._format_datetime(peak['snapshot_time'])}，达到 {cls._format_number(peak['online_user_count'])}；"
            f"最新在线用户为 {cls._format_number(latest['online_user_count'])}，相对区间均值 {cls._format_number(avg_online)}"
            f"{cls._describe_change(latest_online, avg_online, with_prefix=False)}。"
        )

        if latest_online > avg_online * 1.15:
            action = "当前活跃度处于相对高位，可同步加强客服响应、首页资源位和主推商品承接，避免高峰流量白白流失。"
        elif latest_online < avg_online * 0.85:
            action = "当前活跃度低于区间常态，适合做轻量触达、会员提醒或站内推荐，把流量慢慢拉回到稳定水平。"
        else:
            action = "当前活跃规模接近常态，可继续结合高峰时间点安排常规运营动作，并重点关注异常上冲或下滑时刻。"

        return cls._build_insight("在线活跃解析", focus, observation, action)

    @classmethod
    def _build_segment_insight(cls, rows: list[dict[str, Any]]) -> dict[str, Any]:
        focus = "分群图用来判断当前成交用户主要集中在哪类 RFM 人群，从而决定运营资源应该优先投向谁。"
        if not rows:
            return cls._build_placeholder_insight("RFM 分群解析", focus)

        total_users = sum(int(row["user_count"]) for row in rows)
        top_segment = max(rows, key=lambda row: row["user_count"])
        top_share = cls._safe_ratio(float(top_segment["user_count"]), float(total_users)) * 100
        detail = SEGMENT_DETAILS_BY_NAME.get(str(top_segment["segment_name"]))

        observation = (
            f"当前占比最高的人群是“{top_segment['segment_name']}”，共 {cls._format_number(top_segment['user_count'])} 人，"
            f"约占全部分群用户的 {cls._format_percent(top_share)}；该群体平均最近购买间隔为 "
            f"{cls._format_decimal(top_segment['avg_recency_days'])} 天，平均购买频次为 "
            f"{cls._format_decimal(top_segment['avg_frequency'])} 次。"
        )

        if detail is not None:
            action = detail["suggestion"]
        else:
            action = "建议先围绕占比最高的人群设计一套重点运营动作，再逐步补充对其他细分人群的差异化触达。"

        return cls._build_insight("RFM 分群解析", focus, observation, action)

    @classmethod
    def _build_ranking_insight(
        cls,
        rows: list[dict[str, Any]],
        behavior_type: str,
        limit: int,
    ) -> dict[str, Any]:
        behavior_label = BEHAVIOR_LABELS.get(behavior_type, "指标")
        focus = f"榜单用于快速识别当前 {behavior_label} 表现最突出的商品，并判断热度与成交是否匹配。"
        if not rows:
            return cls._build_placeholder_insight("商品榜单解析", focus)

        leader = rows[0]
        leader_conversion = cls._safe_ratio(float(leader["total_buy"]), float(leader["total_pv"])) * 100
        best_conversion_item = max(
            rows,
            key=lambda row: cls._safe_ratio(float(row["total_buy"]), float(row["total_pv"])),
        )

        observation = (
            f"当前 Top {limit} 榜单里，{behavior_label} 排名第一的商品是 {cls._format_number(leader['item_id'])}，"
            f"对应 {behavior_label} 为 {cls._format_number(leader['metric_value'])}；该商品浏览到购买的转化约为 "
            f"{cls._format_percent(leader_conversion)}。榜单中转化效率最高的商品是 {cls._format_number(best_conversion_item['item_id'])}。"
        )

        if behavior_type == "pv" and leader_conversion < 1:
            action = (
                "当前头部商品曝光很高，但转化还没有同步放大。建议先检查头部商品详情页、价格力和评价信任信息，"
                "把高流量商品优先转成高成交商品。"
            )
        elif behavior_type in {"fav", "cart"} and int(leader["total_buy"]) < int(leader["metric_value"]):
            action = (
                f"当前头部商品的{behavior_label}已经说明用户意向较强，可继续配合限时优惠、加购提醒和关联推荐，"
                "把已经有兴趣的用户往成交阶段再推进一步。"
            )
        else:
            action = (
                "建议把头部商品的主图、标题、优惠策略和承接链路拆出来复用，再观察能否把中腰部商品一起带动起来。"
            )

        return cls._build_insight("商品榜单解析", focus, observation, action)

    @staticmethod
    def _split_recent_rows(rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        if len(rows) < 4:
            return rows[-1:], rows[:-1]
        recent_count = min(3, max(len(rows) // 2, 1))
        recent_rows = rows[-recent_count:]
        previous_rows = rows[-(recent_count * 2) : -recent_count]
        if not previous_rows:
            previous_rows = rows[: len(rows) - recent_count]
        return recent_rows, previous_rows

    @staticmethod
    def _describe_change(current: float, previous: float, with_prefix: bool = True) -> str:
        if previous <= 0:
            return "暂无稳定对比基准"

        delta_ratio = (current - previous) / previous * 100
        if abs(delta_ratio) < 1:
            return "基本持平"

        prefix = "较前一阶段" if with_prefix else ""
        direction = "上升" if delta_ratio > 0 else "下降"
        return f"{prefix}{direction}{abs(delta_ratio):.1f}%"

    @staticmethod
    def _safe_ratio(numerator: float, denominator: float) -> float:
        if denominator <= 0:
            return 0.0
        return numerator / denominator

    @staticmethod
    def _hour_gap(first_hour: int, second_hour: int) -> int:
        direct_gap = abs(first_hour - second_hour)
        return min(direct_gap, 24 - direct_gap)

    @staticmethod
    def _format_number(value: Any) -> str:
        return f"{int(round(float(value))):,}"

    @staticmethod
    def _format_decimal(value: Any) -> str:
        return f"{float(value):.2f}"

    @classmethod
    def _format_percent(cls, value: Any) -> str:
        return f"{float(value):.2f}%"

    @staticmethod
    def _format_hour(value: Any) -> str:
        return f"{int(value):02d}:00"

    @staticmethod
    def _format_date(value: Any) -> str:
        if hasattr(value, "isoformat"):
            return value.isoformat()
        return str(value)

    @staticmethod
    def _format_datetime(value: Any) -> str:
        if hasattr(value, "strftime"):
            return value.strftime("%m-%d %H:%M")
        return str(value)
