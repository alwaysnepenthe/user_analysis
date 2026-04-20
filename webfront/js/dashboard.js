const state = {
    apiRoot: "",
    activePage: "sales",
    behaviorType: "pv",
    limit: 10,
    charts: {},
    glossaryLoaded: false,
    glossaryByKey: {},
    glossaryByLabel: {},
    insightCollapsed: {},
    retryTimer: null,
    tooltipElement: null,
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
    initTermTooltip();
    bindEvents();
    loadDashboard();
    window.addEventListener("resize", resizeCharts);
});

function initCharts() {
    state.charts.daily = echarts.init(document.getElementById("dailyTrendChart"));
    state.charts.dailyConversion = echarts.init(document.getElementById("dailyConversionChart"));
    state.charts.funnel = echarts.init(document.getElementById("funnelChart"));
    state.charts.hourly = echarts.init(document.getElementById("hourlyTrendChart"));
    state.charts.online = echarts.init(document.getElementById("onlineTrendChart"));
    state.charts.segment = echarts.init(document.getElementById("segmentChart"));
}

function bindEvents() {
    const limitFilter = document.getElementById("limitFilter");
    const topnav = document.querySelector(".topnav");
    const refreshButton = document.getElementById("refreshButton");
    const behaviorFilter = document.getElementById("behaviorFilter");

    if (refreshButton) {
        refreshButton.addEventListener("click", () => loadDashboard(true));
    }

    document.addEventListener("click", handleInsightToggleClick);

    if (topnav) {
        topnav.addEventListener("click", handlePageSwitchClick);
    }

    if (behaviorFilter) {
        behaviorFilter.addEventListener("click", (event) => {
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
    }

    if (limitFilter) {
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
    }

    syncBehaviorFilter();
    syncLimitSelect();
    renderRankingHeading();
    setActivePage(state.activePage, { resizeCharts: true });
}

function handlePageSwitchClick(event) {
    const button = event.target.closest(".topnav__button");
    if (!button) {
        return;
    }

    const nextPage = button.dataset.pageTarget;
    if (!nextPage || nextPage === state.activePage) {
        return;
    }

    setActivePage(nextPage, { resizeCharts: true });
}

function setActivePage(page, options = {}) {
    const { resizeCharts: shouldResize = false } = options;
    const nextPage = page === "user" ? "user" : "sales";
    const pages = document.querySelectorAll(".dashboard-page");

    state.activePage = nextPage;
    document.body.dataset.activePage = nextPage;

    pages.forEach((pageElement) => {
        pageElement.hidden = pageElement.dataset.page !== nextPage;
    });

    syncPageSwitchButtons();

    if (shouldResize) {
        requestAnimationFrame(() => {
            resizeCharts();
            window.setTimeout(resizeCharts, 120);
        });
    }
}

function syncPageSwitchButtons() {
    const buttons = document.querySelectorAll(".topnav__button");
    buttons.forEach((button) => {
        const isActive = button.dataset.pageTarget === state.activePage;
        button.classList.toggle("is-active", isActive);
        button.setAttribute("aria-pressed", String(isActive));
    });
}

function resizeCharts() {
    Object.values(state.charts).forEach((chart) => {
        if (chart) {
            chart.resize();
        }
    });
}

function initTermTooltip() {
    state.tooltipElement = document.getElementById("termTooltip");
    document.addEventListener("mouseover", handleTermMouseOver);
    document.addEventListener("mouseout", handleTermMouseOut);
    document.addEventListener("focusin", handleTermFocusIn);
    document.addEventListener("focusout", handleTermFocusOut);
}

function handleInsightToggleClick(event) {
    const trigger = event.target.closest(".insight-toggle");
    if (!trigger) {
        return;
    }

    const containerId = trigger.dataset.insightTarget;
    if (!containerId) {
        return;
    }

    state.insightCollapsed[containerId] = !state.insightCollapsed[containerId];
    applyInsightCollapseState(containerId);
}

function handleTermMouseOver(event) {
    const trigger = event.target.closest(".term-help");
    if (!trigger) {
        return;
    }

    showTermTooltip(trigger);
}

function handleTermMouseOut(event) {
    const trigger = event.target.closest(".term-help");
    if (!trigger) {
        return;
    }

    const nextTarget = event.relatedTarget;
    if (nextTarget && trigger.contains(nextTarget)) {
        return;
    }

    hideTermTooltip();
}

function handleTermFocusIn(event) {
    const trigger = event.target.closest(".term-help");
    if (!trigger) {
        return;
    }

    showTermTooltip(trigger);
}

function handleTermFocusOut(event) {
    const trigger = event.target.closest(".term-help");
    if (!trigger) {
        return;
    }

    const nextTarget = event.relatedTarget;
    if (nextTarget && trigger.contains(nextTarget)) {
        return;
    }

    hideTermTooltip();
}

function showTermTooltip(trigger) {
    const tooltip = state.tooltipElement;
    if (!tooltip) {
        return;
    }

    const term = getGlossaryTerm(trigger.dataset.term);
    if (!term) {
        hideTermTooltip();
        return;
    }

    tooltip.innerHTML = `
        <strong class="term-tooltip__title">${escapeHtml(term.label)}</strong>
        <p class="term-tooltip__body">${escapeHtml(term.definition)}</p>
        <p class="term-tooltip__meta">${escapeHtml(term.business_meaning || "")}</p>
    `;
    tooltip.hidden = false;

    const rect = trigger.getBoundingClientRect();
    const tooltipWidth = tooltip.offsetWidth;
    const tooltipHeight = tooltip.offsetHeight;
    const margin = 12;
    const left = Math.min(
        Math.max(rect.left + rect.width / 2 - tooltipWidth / 2, margin),
        window.innerWidth - tooltipWidth - margin,
    );
    const preferredTop = rect.bottom + 10;
    const fallbackTop = rect.top - tooltipHeight - 10;
    const top = preferredTop + tooltipHeight <= window.innerHeight - margin
        ? preferredTop
        : Math.max(fallbackTop, margin);

    tooltip.style.left = `${left}px`;
    tooltip.style.top = `${top}px`;
}

function hideTermTooltip() {
    const tooltip = state.tooltipElement;
    if (!tooltip) {
        return;
    }

    tooltip.hidden = true;
    tooltip.innerHTML = "";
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
        await loadGlossary();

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
        renderDailyConversionChart(daily);
        renderHourlyChart(hourly);
        renderOnlineChart(onlineTimeline);
        renderSegments(segments);
        renderInsightLoadingState();
        renderDecisionLoadingState();

        await Promise.all([
            loadRanking({ refreshInsights: false }),
            loadInsights(),
            loadDecisionDashboard(),
        ]);

        updateLastUpdated(overview.completed_at || new Date().toISOString());
        updateStatus("success", "数据已同步");
    } catch (error) {
        console.error(error);
        const message = error.message || "数据加载失败，请确认 API 容器已经启动且处理流程已经完成首轮分析。";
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

async function loadRanking(options = {}) {
    const { refreshInsights = true } = options;

    try {
        renderRankingHeading();
        const items = await apiGet(`/items/top?behavior_type=${state.behaviorType}&limit=${state.limit}`);
        renderRankingTable(items);
        if (refreshInsights) {
            await loadInsights();
        }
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

async function loadGlossary() {
    if (state.glossaryLoaded) {
        return;
    }

    try {
        const payload = await apiGet("/glossary");
        const terms = Array.isArray(payload) ? payload : payload.terms;
        const glossaryByKey = {};
        const glossaryByLabel = {};

        (terms || []).forEach((term) => {
            if (!term || !term.key) {
                return;
            }

            glossaryByKey[term.key] = term;
            glossaryByLabel[term.label] = term;
        });

        state.glossaryByKey = glossaryByKey;
        state.glossaryByLabel = glossaryByLabel;
        state.glossaryLoaded = true;
    } catch (error) {
        console.warn("failed to load glossary", error);
    }
}

async function loadInsights() {
    try {
        const payload = await apiGet(`/insights/dashboard?behavior_type=${state.behaviorType}&limit=${state.limit}`);
        renderInsights(payload);
    } catch (error) {
        console.warn("failed to load insights", error);
        renderInsightErrorState();
    }
}

async function loadDecisionDashboard() {
    try {
        const payload = await apiGet("/decisions/dashboard");
        renderFunnelModule(payload && payload.funnel);
        renderItemOpportunityModule(payload && payload.item_opportunity);
        renderUserOperationModule(payload && payload.user_operation);
        requestAnimationFrame(() => {
            resizeCharts();
            window.setTimeout(resizeCharts, 120);
        });
    } catch (error) {
        console.warn("failed to load decisions", error);
        renderDecisionErrorState();
    }
}

function renderInsightLoadingState() {
    const loadingCopy = {
        overviewInsight: "正在加载核心指标解析...",
        dailyInsight: "正在加载每日趋势解析...",
        dailyConversionInsight: "正在加载转化分析解析...",
        funnelInsight: "正在加载转化漏斗解析...",
        itemOpportunityInsight: "正在加载商品机会解析...",
        hourlyInsight: "正在加载小时趋势解析...",
        onlineInsight: "正在加载在线活跃解析...",
        segmentsInsight: "正在加载分群解析...",
        userOperationInsight: "正在加载用户运营解析...",
        rankingInsight: "正在加载商品榜单解析...",
    };

    Object.entries(loadingCopy).forEach(([id, text]) => {
        const element = document.getElementById(id);
        if (element) {
            element.innerHTML = `<div class="insight-shell__loading">${escapeHtml(text)}</div>`;
        }
    });
}

function renderInsightErrorState() {
    const message = "暂时无法生成解析内容，稍后会在数据可用后自动恢复。";
    [
        "overviewInsight",
        "dailyInsight",
        "dailyConversionInsight",
        "funnelInsight",
        "itemOpportunityInsight",
        "hourlyInsight",
        "onlineInsight",
        "segmentsInsight",
        "userOperationInsight",
        "rankingInsight",
    ].forEach((id) => renderInsight(id, null, message));
}

function renderDecisionLoadingState() {
    const funnelMetrics = document.getElementById("funnelMetrics");
    const itemOpportunityBoard = document.getElementById("itemOpportunityBoard");
    const userOperationBoard = document.getElementById("userOperationBoard");

    if (funnelMetrics) {
        funnelMetrics.innerHTML = `<div class="decision-metric decision-metric--placeholder">正在加载转化漏斗数据...</div>`;
    }

    if (itemOpportunityBoard) {
        itemOpportunityBoard.innerHTML = `<div class="decision-card decision-card--placeholder">正在加载商品机会分析...</div>`;
    }

    if (userOperationBoard) {
        userOperationBoard.innerHTML = `<div class="decision-card decision-card--placeholder">正在加载用户运营分析...</div>`;
    }
}

function renderDecisionErrorState() {
    const funnelMetrics = document.getElementById("funnelMetrics");
    const itemOpportunityBoard = document.getElementById("itemOpportunityBoard");
    const userOperationBoard = document.getElementById("userOperationBoard");

    if (funnelMetrics) {
        funnelMetrics.innerHTML = `<div class="decision-metric decision-metric--placeholder">暂时无法加载转化漏斗数据</div>`;
    }

    if (itemOpportunityBoard) {
        itemOpportunityBoard.innerHTML = `<div class="decision-card decision-card--placeholder">暂时无法加载商品机会分析</div>`;
    }

    if (userOperationBoard) {
        userOperationBoard.innerHTML = `<div class="decision-card decision-card--placeholder">暂时无法加载用户运营分析</div>`;
    }

    renderFunnelChart([]);
    renderInsight("funnelInsight", null, "暂时无法生成转化漏斗解析。");
    renderInsight("itemOpportunityInsight", null, "暂时无法生成商品机会解析。");
    renderInsight("userOperationInsight", null, "暂时无法生成用户运营解析。");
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

function renderInsights(payload) {
    renderInsight("overviewInsight", payload && payload.overview);
    renderInsight("dailyInsight", payload && payload.daily);
    renderInsight("dailyConversionInsight", payload && payload.daily_conversion);
    renderInsight("hourlyInsight", payload && payload.hourly);
    renderInsight("onlineInsight", payload && payload.online);
    renderInsight("segmentsInsight", payload && payload.segments);
    renderInsight("rankingInsight", payload && payload.ranking);
}

function renderInsight(containerId, insight, fallbackText = "当前暂无可展示的解析内容。") {
    const container = document.getElementById(containerId);
    if (!container) {
        return;
    }

    if (!insight || !Array.isArray(insight.sections) || !insight.sections.length) {
        container.classList.remove("is-collapsed");
        container.innerHTML = `<div class="insight-shell__loading">${escapeHtml(fallbackText)}</div>`;
        return;
    }

    const isCollapsed = Boolean(state.insightCollapsed[containerId]);
    container.classList.toggle("is-collapsed", isCollapsed);

    container.innerHTML = `
        <div class="insight-block${isCollapsed ? " is-collapsed" : ""}">
            <div class="insight-block__head">
                <div>
                    <strong class="insight-block__title">${escapeHtml(insight.title || "解析")}</strong>
                </div>
                <button
                    class="insight-toggle"
                    type="button"
                    data-insight-target="${escapeHtml(containerId)}"
                    aria-expanded="${String(!isCollapsed)}"
                >
                    ${isCollapsed ? "展开解析" : "收起解析"}
                </button>
            </div>
            <div class="insight-block__summary">
                ${insight.sections.map((section) => `
                    <div class="insight-block__line">
                        <strong class="insight-block__segment-label">${escapeHtml(section.label || "")}</strong>
                        <span class="insight-block__segment-text">${escapeHtml(section.text || "")}</span>
                    </div>
                `).join("")}
            </div>
        </div>
    `;
}

function applyInsightCollapseState(containerId) {
    const container = document.getElementById(containerId);
    if (!container) {
        return;
    }

    const block = container.querySelector(".insight-block");
    const toggle = container.querySelector(".insight-toggle");
    if (!block || !toggle) {
        return;
    }

    const isCollapsed = Boolean(state.insightCollapsed[containerId]);
    container.classList.toggle("is-collapsed", isCollapsed);
    block.classList.toggle("is-collapsed", isCollapsed);
    toggle.textContent = isCollapsed ? "展开解析" : "收起解析";
    toggle.setAttribute("aria-expanded", String(!isCollapsed));

    requestAnimationFrame(() => {
        resizeCharts();
        window.setTimeout(resizeCharts, 120);
    });
}

function renderDailyChart(rows) {
    state.charts.daily.setOption({
        color: [chartPalette[0], chartPalette[5], chartPalette[3]],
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
        yAxis: {
            type: "value",
            name: "流量 / 成交次数",
            axisLabel: { color: "#547089", margin: 12 },
            splitLine: { lineStyle: { color: "rgba(58, 94, 126, 0.14)" } },
        },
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
        ],
    });
}

function renderDailyConversionChart(rows) {
    state.charts.dailyConversion.setOption({
        color: [chartPalette[5], chartPalette[4], chartPalette[2]],
        animationDuration: 700,
        tooltip: { trigger: "axis" },
        legend: {
            top: 0,
            textStyle: { color: "#547089", fontWeight: 600 },
        },
        grid: { left: 58, right: 70, top: 44, bottom: 32, containLabel: true },
        xAxis: {
            type: "category",
            data: rows.map((row) => row.stat_date),
            axisLine: { lineStyle: { color: "#9ab0c3" } },
            axisLabel: { color: "#547089" },
        },
        yAxis: [
            {
                type: "value",
                name: "用户数",
                axisLabel: { color: "#547089", margin: 12 },
                splitLine: { lineStyle: { color: "rgba(58, 94, 126, 0.14)" } },
            },
            {
                type: "value",
                name: "访客支付转化率",
                axisLabel: { color: "#547089", formatter: "{value}%", margin: 12 },
                splitLine: { show: false },
            },
        ],
        series: [
            {
                name: "独立访客数",
                type: "bar",
                barMaxWidth: 18,
                data: rows.map((row) => row.uv_count),
                itemStyle: { borderRadius: [8, 8, 0, 0] },
            },
            {
                name: "支付用户数",
                type: "bar",
                barMaxWidth: 18,
                data: rows.map((row) => row.buy_user_count),
                itemStyle: { borderRadius: [8, 8, 0, 0] },
            },
            {
                name: "访客支付转化率",
                type: "line",
                yAxisIndex: 1,
                smooth: true,
                symbolSize: 7,
                data: rows.map((row) => row.payment_rate),
            },
        ],
    });
}

function renderFunnelModule(payload) {
    const steps = payload && Array.isArray(payload.steps) ? payload.steps : [];
    const funnelMetrics = document.getElementById("funnelMetrics");

    renderFunnelChart(steps);

    if (funnelMetrics) {
        if (!steps.length) {
            funnelMetrics.innerHTML = `<div class="decision-metric decision-metric--placeholder">当前暂无转化漏斗数据</div>`;
        } else {
            funnelMetrics.innerHTML = steps.map((step, index) => `
                <article class="decision-metric">
                    <span class="decision-metric__label">${escapeHtml(step.label)}</span>
                    <strong class="decision-metric__value">${formatInteger(step.value)}</strong>
                    <span class="decision-metric__meta">${index === 0 ? "流量入口" : `上一步承接 ${formatPercent(step.from_previous_rate)}`}</span>
                    <span class="decision-metric__meta">${index === 0 ? "累计留存 100.00%" : `从浏览累计 ${formatPercent(step.from_start_rate)}`}</span>
                </article>
            `).join("");
        }
    }

    renderInsight("funnelInsight", payload && payload.insight, "当前暂无转化漏斗解析。");
}

function renderFunnelChart(steps) {
    if (!steps.length) {
        state.charts.funnel.setOption({
            title: {
                text: "暂无漏斗数据",
                left: "center",
                top: "middle",
                textStyle: { color: "#7f95a8", fontSize: 15, fontWeight: 600 },
            },
            tooltip: {},
            series: [],
        }, true);
        return;
    }

    state.charts.funnel.setOption({
        color: [chartPalette[0], chartPalette[1], chartPalette[2], chartPalette[3]],
        animationDuration: 700,
        tooltip: {
            trigger: "item",
            formatter: ({ name, value, data }) => {
                const lines = [
                    `${name}: ${formatInteger(value)}`,
                    `从浏览累计 ${formatPercent(data.fromStartRate)}`,
                ];
                if (data.fromPreviousRate !== null) {
                    lines.push(`上一步承接 ${formatPercent(data.fromPreviousRate)}`);
                }
                return lines.join("<br>");
            },
        },
        series: [
            {
                type: "funnel",
                left: "10%",
                top: 18,
                bottom: 18,
                width: "80%",
                minSize: "18%",
                maxSize: "100%",
                sort: "descending",
                gap: 6,
                label: {
                    show: true,
                    position: "inside",
                    formatter: ({ name, value }) => `${name}\n${formatInteger(value)}`,
                    color: "#fff",
                    fontWeight: 700,
                },
                itemStyle: {
                    borderColor: "#fff",
                    borderWidth: 2,
                    borderRadius: 8,
                },
                data: steps.map((step) => ({
                    name: step.label,
                    value: step.value,
                    fromStartRate: step.from_start_rate,
                    fromPreviousRate: step.key === "pv" ? null : step.from_previous_rate,
                })),
            },
        ],
    }, true);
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
    if (!segmentList) {
        return;
    }

    segmentList.innerHTML = rows.map((row) => `
        <article class="segment-item">
            <div class="segment-item__head">
                <div class="segment-item__title">
                    <span class="segment-item__name">${escapeHtml(row.segment_name)}</span>
                    ${renderGlossaryButtonByLabel(row.segment_name, "查看该分群定义")}
                </div>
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

function renderItemOpportunityModule(payload) {
    const board = document.getElementById("itemOpportunityBoard");
    const categories = payload && Array.isArray(payload.categories) ? payload.categories : [];
    const totalOpportunityItems = categories.reduce(
        (sum, category) => sum + Number(category && category.item_count ? category.item_count : 0),
        0,
    );

    if (board) {
        if (!categories.length) {
            board.innerHTML = `<div class="decision-card decision-card--placeholder">当前暂无商品机会分析</div>`;
        } else {
            board.innerHTML = categories.map((category) => `
                <article class="decision-card decision-card--${escapeHtml(category.key)}">
                    <div class="decision-card__head">
                        <div>
                            <span class="decision-card__badge">${escapeHtml(category.label)}</span>
                            <p class="decision-card__description">${escapeHtml(category.description || "")}</p>
                        </div>
                        <strong class="decision-card__count">${formatInteger(category.item_count)}</strong>
                    </div>
                    <div class="decision-card__metrics">
                        <div class="decision-card__metric">
                            <span>商品数</span>
                            <strong>${formatInteger(category.item_count)}</strong>
                        </div>
                        <div class="decision-card__metric">
                            <span>平均转化率</span>
                            <strong>${formatPercent(
                                totalOpportunityItems
                                    ? Number(category.item_count || 0) / totalOpportunityItems * 100
                                    : Number(category.item_share || 0)
                            )}</strong>
                        </div>
                    </div>
                    <div class="decision-card__items">
                        ${(category.items || []).length ? category.items.map((item) => `
                            <span class="decision-chip">
                                商品ID ${formatInteger(item.item_id)}
                            </span>
                        `).join("") : '<span class="decision-chip decision-chip--muted">暂无代表商品</span>'}
                    </div>
                    <p class="decision-card__action">${escapeHtml(category.action_hint || "")}</p>
                </article>
            `).join("");

            board.querySelectorAll(".decision-card__metrics .decision-card__metric:nth-child(2) span").forEach((label) => {
                label.textContent = "商品占比";
            });
        }
    }

    renderInsight("itemOpportunityInsight", payload && payload.insight, "当前暂无商品机会解析。");
}

function renderUserOperationModule(payload) {
    const board = document.getElementById("userOperationBoard");
    const groups = payload && Array.isArray(payload.groups) ? payload.groups : [];

    if (board) {
        if (!groups.length) {
            board.innerHTML = `<div class="decision-card decision-card--placeholder">当前暂无用户运营分析</div>`;
        } else {
            board.innerHTML = groups.map((group) => `
                <article class="operation-card operation-card--${escapeHtml(group.key)}">
                    <div class="operation-card__head">
                        <div class="operation-card__titleblock">
                            <span class="operation-card__badge">${escapeHtml(group.label)}</span>
                            <span class="operation-card__priority">优先级 ${escapeHtml(group.priority || "--")}</span>
                        </div>
                        <strong class="operation-card__count">${formatInteger(group.user_count)}</strong>
                    </div>
                    <div class="operation-card__metrics">
                        <div class="operation-card__metric">
                            <span>人群占比</span>
                            <strong>${formatPercent(group.user_share)}</strong>
                        </div>
                        <div class="operation-card__metric">
                            <span>平均最近消费天数</span>
                            <strong>${formatDecimal(group.avg_recency_days)}</strong>
                        </div>
                        <div class="operation-card__metric">
                            <span>平均购买频次</span>
                            <strong>${formatDecimal(group.avg_frequency)}</strong>
                        </div>
                    </div>
                    <p class="operation-card__description">${escapeHtml(group.description || "")}</p>
                    <p class="operation-card__action">${escapeHtml(group.action_hint || "")}</p>
                </article>
            `).join("");
        }
    }

    renderInsight("userOperationInsight", payload && payload.insight, "当前暂无用户运营解析。");
}

function renderRankingHeading() {
    const label = behaviorLabels[state.behaviorType] || "指标";
    setText("rankingTitle", `商品 ${label}排行`);
    setText("rankingSummary", `当前按 ${label} 排序，展示 Top ${state.limit} 商品的完整行为结果`);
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

function renderGlossaryButtonByLabel(label, ariaLabel = "查看术语定义") {
    const term = state.glossaryByLabel[label];
    if (!term) {
        return "";
    }

    return `<button class="term-help" type="button" data-term="${escapeHtml(term.key)}" aria-label="${escapeHtml(ariaLabel)}">?</button>`;
}

function getGlossaryTerm(termKey) {
    if (!termKey) {
        return null;
    }

    return state.glossaryByKey[termKey] || state.glossaryByLabel[termKey] || null;
}

function renderRankingTable(rows) {
    const tbody = document.getElementById("rankingTableBody");
    if (!tbody) {
        return;
    }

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
    if (!element) {
        return;
    }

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
    if (!element) {
        return;
    }

    element.className = `status-pill status-pill--${type}`;
    element.textContent = text;
}

function showNotice(message) {
    const notice = document.getElementById("dashboardNotice");
    if (!notice) {
        return;
    }

    notice.hidden = false;
    notice.textContent = message;
}

function hideNotice() {
    const notice = document.getElementById("dashboardNotice");
    if (!notice) {
        return;
    }

    notice.hidden = true;
    notice.textContent = "";
}

function setText(id, value) {
    const element = document.getElementById(id);
    if (element) {
        element.textContent = value;
    }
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
