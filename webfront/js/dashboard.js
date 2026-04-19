const state = {
    apiRoot: "",
    behaviorType: "pv",
    limit: 10,
    charts: {},
    retryTimer: null,
};

const behaviorLabels = {
    pv: "浏览量",
    fav: "收藏量",
    cart: "加购量",
    buy: "购买量",
};

const chartPalette = ["#2878ff", "#16b5d5", "#1e9f8a", "#ef7d32", "#d99c21", "#314255"];

document.addEventListener("DOMContentLoaded", () => {
    initCharts();
    bindEvents();
    loadDashboard();
    window.addEventListener("resize", () => {
        Object.values(state.charts).forEach((chart) => chart && chart.resize());
    });
});

function initCharts() {
    state.charts.daily = echarts.init(document.getElementById("dailyTrendChart"));
    state.charts.hourly = echarts.init(document.getElementById("hourlyTrendChart"));
    state.charts.online = echarts.init(document.getElementById("onlineTrendChart"));
    state.charts.segment = echarts.init(document.getElementById("segmentChart"));
}

function bindEvents() {
    const limitFilter = document.getElementById("limitFilter");

    document.getElementById("refreshButton").addEventListener("click", () => loadDashboard(true));
    document.getElementById("behaviorFilter").addEventListener("click", (event) => {
        const button = event.target.closest(".filter-pill");
        if (!button) {
            return;
        }

        const nextValue = button.dataset.value;
        if (!nextValue || nextValue === state.behaviorType) {
            return;
        }

        state.behaviorType = nextValue;
        syncBehaviorFilter();
        renderRankingHeading();
        loadRanking();
    });
    limitFilter.addEventListener("change", (event) => {
        const nextValue = Number(event.target.value);
        if (!nextValue || nextValue === state.limit) {
            syncLimitSelect();
            return;
        }

        state.limit = nextValue;
        syncLimitSelect();
        loadRanking();
    });

    syncBehaviorFilter();
    syncLimitSelect();
    renderRankingHeading();
}

async function loadDashboard(forceRefresh = false) {
    if (state.retryTimer) {
        clearTimeout(state.retryTimer);
        state.retryTimer = null;
    }

    updateStatus("loading", forceRefresh ? "刷新数据中" : "连接 API 中");
    hideNotice();

    try {
        state.apiRoot = state.apiRoot || await resolveApiRoot();
        updateApiBaseDisplay();

        const [overview, daily, hourly, segments, onlineTimeline, onlineLatest] = await Promise.all([
            apiGet("/overview"),
            apiGet("/trends/daily"),
            apiGet("/trends/hourly"),
            apiGet("/segments"),
            apiGet("/online-users/timeline?limit=240"),
            apiGet("/online-users/latest"),
        ]);

        renderOverview(overview, onlineLatest);
        renderDailyChart(daily);
        renderHourlyChart(hourly);
        renderOnlineChart(onlineTimeline);
        renderSegments(segments);
        await loadRanking();
        updateLastUpdated(overview.completed_at || new Date().toISOString());
        updateStatus("success", "数据已同步");
    } catch (error) {
        console.error(error);
        const message = error.message || "数据加载失败，请确认 api 容器已启动且 processor 已完成首轮分析。";
        if (message.includes("No analysis data available") || message.includes("No online user snapshot available")) {
            updateStatus("loading", "等待首轮分析完成");
            showNotice("处理程序正在生成首轮分析结果，页面会在 15 秒后自动重试。");
            state.retryTimer = setTimeout(() => loadDashboard(), 15000);
            return;
        }

        updateStatus("error", "接口不可用");
        showNotice(message);
    }
}

async function loadRanking() {
    try {
        renderRankingHeading();
        const items = await apiGet(`/items/top?behavior_type=${state.behaviorType}&limit=${state.limit}`);
        renderRankingTable(items);
    } catch (error) {
        console.error(error);
        renderRankingTable([]);
        showNotice(error.message || "商品排行加载失败。");
    }
}

async function resolveApiRoot() {
    const url = new URL(window.location.href);
    const queryOrigin = url.searchParams.get("apiOrigin");
    const bodyOrigin = document.body.dataset.apiOrigin;
    const candidates = [
        queryOrigin,
        bodyOrigin,
        window.location.protocol.startsWith("http") ? window.location.origin : "",
        "http://localhost:8000",
    ].filter(Boolean);

    for (const candidate of [...new Set(candidates)]) {
        try {
            const response = await fetch(`${candidate}/health`, { headers: { Accept: "application/json" } });
            if (response.ok) {
                return candidate;
            }
        } catch (error) {
            console.warn(`health check failed for ${candidate}`, error);
        }
    }

    throw new Error("未找到可用的 API 服务，请先启动 api 容器。");
}

async function apiGet(path) {
    const response = await fetch(`${state.apiRoot}/api/v1${path}`, {
        headers: { Accept: "application/json" },
    });

    if (!response.ok) {
        let message = `请求失败: ${response.status}`;
        try {
            const payload = await response.json();
            message = payload.detail || message;
        } catch (error) {
            console.warn("failed to parse error payload", error);
        }
        throw new Error(message);
    }

    return response.json();
}

function renderOverview(overview, onlineLatest) {
    setText("analysisPeriod", `${overview.analysis_start} 至 ${overview.analysis_end} · 数据文件 ${overview.source_file}`);
    setText("overviewSummary", `总事件 ${formatInteger(overview.total_events)} 次，支付用户 ${formatInteger(overview.total_buy_users)} 人`);
    setText("runIdValue", overview.run_id);
    setText("sourceFileValue", overview.source_file);
    setText("paymentRate", formatPercent(overview.payment_rate));
    setText("avgPvPerUser", formatDecimal(overview.avg_pv_per_user));
    setText("avgBuyPerUser", formatDecimal(overview.avg_buy_per_user));

    animateMetric("kpiPv", overview.total_pv, formatInteger);
    animateMetric("kpiUv", overview.total_uv, formatInteger);
    animateMetric("kpiFav", overview.total_fav, formatInteger);
    animateMetric("kpiCart", overview.total_cart, formatInteger);
    animateMetric("kpiBuy", overview.total_buy, formatInteger);
    animateMetric("kpiOnline", onlineLatest.online_user_count, formatInteger);

    setText("onlineFootnote", `最近快照 ${formatDateTime(onlineLatest.snapshot_time)}`);
    setText("onlineLatestTime", formatDateTime(onlineLatest.snapshot_time));
}

function renderDailyChart(rows) {
    state.charts.daily.setOption({
        color: [chartPalette[0], chartPalette[5], chartPalette[3], chartPalette[4]],
        animationDuration: 700,
        tooltip: { trigger: "axis" },
        legend: {
            top: 0,
            textStyle: { color: "#547089", fontWeight: 600 },
        },
        grid: { left: 60, right: 68, top: 48, bottom: 36, containLabel: true },
        xAxis: {
            type: "category",
            data: rows.map((row) => row.stat_date),
            axisLine: { lineStyle: { color: "#9ab0c3" } },
            axisLabel: { color: "#547089" },
        },
        yAxis: [
            {
                type: "value",
                name: "访问 / 成交",
                axisLabel: { color: "#547089", margin: 12 },
                splitLine: { lineStyle: { color: "rgba(58, 94, 126, 0.14)" } },
            },
            {
                type: "value",
                name: "支付转化率",
                axisLabel: { color: "#547089", formatter: "{value}%", margin: 12 },
                splitLine: { show: false },
            },
        ],
        series: [
            {
                name: "浏览次数",
                type: "line",
                smooth: true,
                symbolSize: 8,
                data: rows.map((row) => row.pv_count),
                areaStyle: {
                    color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                        { offset: 0, color: "rgba(40, 120, 255, 0.26)" },
                        { offset: 1, color: "rgba(40, 120, 255, 0.03)" },
                    ]),
                },
            },
            {
                name: "独立访客",
                type: "line",
                smooth: true,
                symbolSize: 8,
                data: rows.map((row) => row.uv_count),
            },
            {
                name: "购买次数",
                type: "bar",
                barMaxWidth: 18,
                data: rows.map((row) => row.buy_count),
                itemStyle: { borderRadius: [8, 8, 0, 0] },
            },
            {
                name: "支付转化率",
                type: "line",
                yAxisIndex: 1,
                smooth: true,
                symbolSize: 8,
                data: rows.map((row) => row.payment_rate),
            },
        ],
    });
}

function renderHourlyChart(rows) {
    state.charts.hourly.setOption({
        color: [chartPalette[1], chartPalette[3], chartPalette[2]],
        animationDuration: 700,
        tooltip: { trigger: "axis" },
        legend: {
            top: 0,
            textStyle: { color: "#547089", fontWeight: 600 },
        },
        grid: { left: 58, right: 26, top: 44, bottom: 32, containLabel: true },
        xAxis: {
            type: "category",
            data: rows.map((row) => `${String(row.stat_hour).padStart(2, "0")}:00`),
            axisLine: { lineStyle: { color: "#9ab0c3" } },
            axisLabel: { color: "#547089", interval: 1 },
        },
        yAxis: {
            type: "value",
            axisLabel: { color: "#547089", margin: 12 },
            splitLine: { lineStyle: { color: "rgba(58, 94, 126, 0.14)" } },
        },
        series: [
            {
                name: "浏览次数",
                type: "bar",
                barMaxWidth: 16,
                data: rows.map((row) => row.pv_count),
                itemStyle: { borderRadius: [6, 6, 0, 0] },
            },
            {
                name: "购买次数",
                type: "line",
                smooth: true,
                symbolSize: 7,
                data: rows.map((row) => row.buy_count),
            },
            {
                name: "支付用户",
                type: "line",
                smooth: true,
                symbolSize: 6,
                data: rows.map((row) => row.buy_user_count),
            },
        ],
    });
}

function renderOnlineChart(rows) {
    const timeAxis = rows.map((row) => formatTime(row.snapshot_time));
    state.charts.online.setOption({
        color: [chartPalette[2]],
        animationDuration: 700,
        tooltip: { trigger: "axis" },
        grid: { left: 56, right: 18, top: 20, bottom: 28, containLabel: true },
        xAxis: {
            type: "category",
            data: timeAxis,
            boundaryGap: false,
            axisLine: { lineStyle: { color: "#9ab0c3" } },
            axisLabel: { color: "#547089", interval: Math.max(Math.floor(timeAxis.length / 5), 1) },
        },
        yAxis: {
            type: "value",
            axisLabel: { color: "#547089", margin: 12 },
            splitLine: { lineStyle: { color: "rgba(58, 94, 126, 0.14)" } },
        },
        series: [
            {
                name: "在线用户",
                type: "line",
                smooth: true,
                symbol: "none",
                lineStyle: { width: 3 },
                areaStyle: {
                    color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                        { offset: 0, color: "rgba(30, 159, 138, 0.24)" },
                        { offset: 1, color: "rgba(30, 159, 138, 0.02)" },
                    ]),
                },
                data: rows.map((row) => row.online_user_count),
            },
        ],
    });
}

function renderSegments(rows) {
    state.charts.segment.setOption({
        color: chartPalette,
        animationDuration: 700,
        tooltip: {
            trigger: "item",
            formatter: ({ name, value, percent }) => `${name}<br>${formatInteger(value)} 人 · ${percent}%`,
        },
        series: [
            {
                type: "pie",
                radius: ["47%", "68%"],
                center: ["49%", "48.5%"],
                avoidLabelOverlap: false,
                label: { show: false },
                labelLine: { show: false },
                itemStyle: {
                    borderRadius: 10,
                    borderColor: "#fff",
                    borderWidth: 3,
                },
                data: rows.map((row) => ({ name: row.segment_name, value: row.user_count })),
            },
        ],
        graphic: [
            {
                type: "text",
                left: "center",
                top: "45%",
                style: {
                    text: "用户分群",
                    fill: "#547089",
                    font: '600 11px "Avenir Next", "PingFang SC", sans-serif',
                },
            },
            {
                type: "text",
                left: "center",
                top: "50.5%",
                style: {
                    text: formatInteger(rows.reduce((sum, row) => sum + row.user_count, 0)),
                    fill: "#163047",
                    font: '700 20px "DIN Numeric", "Avenir Next", sans-serif',
                },
            },
        ],
    });

    const segmentList = document.getElementById("segmentList");
    segmentList.innerHTML = rows.map((row) => `
        <article class="segment-item">
            <div class="segment-item__head">
                <span class="segment-item__name">${escapeHtml(row.segment_name)}</span>
                <strong class="segment-item__count">${formatInteger(row.user_count)}</strong>
            </div>
            <div class="segment-item__meta">
                <div>
                    <span>平均最近消费天数</span>
                    <strong>${formatDecimal(row.avg_recency_days)}</strong>
                </div>
                <div>
                    <span>平均购买频次</span>
                    <strong>${formatDecimal(row.avg_frequency)}</strong>
                </div>
            </div>
        </article>
    `).join("");
}

function renderRankingHeading() {
    const label = behaviorLabels[state.behaviorType];
    setText("rankingTitle", `商品 ${label}排行`);
    setText("rankingSummary", `当前按 ${label} 排序，展示 Top ${state.limit} 商品的完整行为结构`);
    setText("metricColumnTitle", `当前指标 · ${label}`);
}

function syncBehaviorFilter() {
    const buttons = document.querySelectorAll("#behaviorFilter .filter-pill");
    buttons.forEach((button) => {
        const isActive = button.dataset.value === state.behaviorType;
        button.classList.toggle("is-active", isActive);
        button.setAttribute("aria-pressed", String(isActive));
    });
}

function syncLimitSelect() {
    const select = document.getElementById("limitFilter");
    const label = document.getElementById("limitFilterValue");

    if (select) {
        select.value = String(state.limit);
    }

    if (label) {
        label.textContent = `Top ${state.limit}`;
    }
}

function renderRankingTable(rows) {
    const tbody = document.getElementById("rankingTableBody");
    if (!rows.length) {
        tbody.innerHTML = `<tr><td colspan="9" class="table-empty">暂无商品排行数据</td></tr>`;
        return;
    }

    tbody.innerHTML = rows.map((row, index) => `
        <tr>
            <td><span class="rank-badge">${index + 1}</span></td>
            <td class="mono-value">${formatInteger(row.item_id)}</td>
            <td class="mono-value">${formatInteger(row.item_category_id)}</td>
            <td class="metric-emphasis">${formatInteger(row.metric_value)}</td>
            <td class="mono-value">${formatInteger(row.total_pv)}</td>
            <td class="mono-value">${formatInteger(row.total_fav)}</td>
            <td class="mono-value">${formatInteger(row.total_cart)}</td>
            <td class="mono-value">${formatInteger(row.total_buy)}</td>
            <td>${formatDateTime(row.last_event_at)}</td>
        </tr>
    `).join("");
}

function animateMetric(id, targetValue, formatter) {
    const element = document.getElementById(id);
    const startValue = Number(element.dataset.rawValue || 0);
    const endValue = Number(targetValue || 0);
    const duration = 700;
    const startTime = performance.now();

    function tick(now) {
        const progress = Math.min((now - startTime) / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3);
        const current = startValue + (endValue - startValue) * eased;
        element.textContent = formatter(current);
        if (progress < 1) {
            requestAnimationFrame(tick);
        } else {
            element.textContent = formatter(endValue);
            element.dataset.rawValue = String(endValue);
        }
    }

    requestAnimationFrame(tick);
}

function updateApiBaseDisplay() {
    const element = document.getElementById("apiBaseValue");
    if (element) {
        element.textContent = `${state.apiRoot}/api/v1`;
    }
}

function updateLastUpdated(value) {
    setText("lastUpdatedValue", formatDateTime(value));
}

function updateStatus(type, text) {
    const element = document.getElementById("apiStatus");
    element.className = `status-pill status-pill--${type}`;
    element.textContent = text;
}

function showNotice(message) {
    const notice = document.getElementById("dashboardNotice");
    notice.hidden = false;
    notice.textContent = message;
}

function hideNotice() {
    const notice = document.getElementById("dashboardNotice");
    notice.hidden = true;
    notice.textContent = "";
}

function setText(id, value) {
    document.getElementById(id).textContent = value;
}

function formatInteger(value) {
    return Number(value || 0).toLocaleString("zh-CN", { maximumFractionDigits: 0 });
}

function formatDecimal(value) {
    return Number(value || 0).toLocaleString("zh-CN", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
    });
}

function formatPercent(value) {
    return `${formatDecimal(value)}%`;
}

function formatDateTime(value) {
    if (!value) {
        return "--";
    }
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) {
        return value;
    }
    return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")} ${String(date.getHours()).padStart(2, "0")}:${String(date.getMinutes()).padStart(2, "0")}`;
}

function formatTime(value) {
    if (!value) {
        return "--";
    }
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) {
        return value;
    }
    return `${String(date.getHours()).padStart(2, "0")}:${String(date.getMinutes()).padStart(2, "0")}`;
}

function escapeHtml(value) {
    return String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#39;");
}
