/* 二手房估价实验室 · 前端渲染
 * 只使用原生 DOM / SVG，不引入图表库，保证离线可运行。
 */

const NS = "http://www.w3.org/2000/svg";
const REPO_URL = "https://github.com/cyb777520/ml-housing-lab";
const COLORS = {
  ink: "#14211d",
  muted: "#6d766e",
  line: "rgba(20,33,29,0.14)",
  grid: "rgba(20,33,29,0.08)",
  blue: "#35658f",
  coral: "#df5531",
  teal: "#1f7a6c",
  gold: "#e1ad3f",
  purple: "#7c5aa6",
  paper: "#fffdf8",
};

const state = {
  area: 96,
  clean: true,
  impute: "median",
  data: null,
  request: 0,
};

const $ = (selector) => document.querySelector(selector);

const fmt = (value, digits = 1) => {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return "—";
  return Number(value).toFixed(digits);
};
const fmtInt = (value) => Math.round(Number(value)).toLocaleString("zh-CN");

function node(tag, attrs = {}, parent = null, text = null) {
  const element = document.createElementNS(NS, tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value !== null && value !== undefined) element.setAttribute(key, String(value));
  }
  if (text !== null) element.textContent = text;
  if (parent) parent.appendChild(element);
  return element;
}

function clear(element) {
  while (element.firstChild) element.removeChild(element.firstChild);
}

function text(parent, x, y, value, attrs = {}) {
  return node("text", { x, y, ...attrs }, parent, value);
}

/* ---------- 本地预测：用后端返回的统计量，拖动时无需反复请求 ---------- */

function predictLocal(area) {
  const model = state.data.model;
  const stats = state.data.prediction_stats;
  const estimate = model.slope * area + model.intercept;
  const se = stats.residual_std * Math.sqrt(
    1 + 1 / stats.n_train + Math.pow(area - stats.x_mean, 2) / stats.sxx
  );
  return {
    estimate,
    lower: estimate - stats.t * se,
    upper: estimate + stats.t * se,
    unit: estimate / area,
  };
}

/* ---------- 主加载与状态 ---------- */

async function loadData() {
  const seq = ++state.request;
  document.body.classList.add("is-loading");
  const url = `/api/analysis?clean=${state.clean ? 1 : 0}&impute=${state.impute}&area=${state.area}`;
  try {
    const response = await fetch(url);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    if (seq !== state.request) return;
    state.data = data;
    renderAll();
  } catch (error) {
    if (seq !== state.request) return;
    const price = $("#price");
    if (price) price.textContent = "—";
    const note = $("#pi");
    if (note) note.textContent = "无法连接本地服务，请运行 python app/server.py";
    console.error(error);
  } finally {
    if (seq === state.request) document.body.classList.remove("is-loading");
  }
}

function updateArea(raw) {
  const area = Math.max(35, Math.min(160, Number(raw) || 96));
  state.area = area;
  $("#area").value = String(area);
  $("#area-range").value = String(area);
  $("#price-area").textContent = fmt(area, 0);
  if (!state.data) return;
  renderPrice();
  renderChart();
  const price = $("#price");
  price.classList.remove("pop");
  void price.offsetWidth;
  price.classList.add("pop");
}

/* ---------- 渲染 ---------- */

function renderAll() {
  renderHero();
  renderPrice();
  renderMetrics();
  renderChart();
  renderLoss();
  renderResidual();
  renderCompare();
}

function renderHero() {
  const { data } = state;
  $("#hero-total").textContent = fmtInt(data.data.n_total);
  $("#hero-train").textContent = fmtInt(data.data.n_train);
  $("#hero-test").textContent = fmtInt(data.data.n_test);
  renderSpark();
}

function renderPrice() {
  const { data } = state;
  const p = predictLocal(state.area);
  $("#price").textContent = fmt(p.estimate, 1);
  $("#unit-price").textContent = fmt(p.unit, 2);
  $("#pi").textContent = `${fmt(p.lower, 1)} – ${fmt(p.upper, 1)}`;
  $("#equation").textContent = data.model.equation;
  $("#r2-train").textContent = fmt(data.metrics.train.r2, 3);
  $("#price-tag").textContent = !data.config.clean
    ? "包含异常值"
    : data.config.impute === "median"
      ? "中位数填补"
      : "删除缺失行";
  $("#price-tag").classList.toggle("warn", !data.config.clean);
  $("#price-area").textContent = fmt(state.area, 0);
}

function renderMetrics() {
  const { data } = state;
  $("#m-train").textContent = fmt(data.metrics.train.rmse, 2);
  $("#m-test").textContent = fmt(data.metrics.test.rmse, 2);
  $("#m-loo").textContent = fmt(data.cv.loocv.rmse, 2);
  $("#m-note").textContent = `n = ${data.data.n_train} / ${data.data.n_test}`;

  const body = $("#metric-body");
  body.innerHTML = "";
  const rows = [
    ["RMSE", data.metrics.train.rmse, data.metrics.test.rmse, data.cv.loocv.rmse],
    ["MAE", data.metrics.train.mae, data.metrics.test.mae, data.cv.loocv.mae],
    ["R²", data.metrics.train.r2, data.metrics.test.r2, data.cv.loocv.r2],
  ];
  for (const [name, train, test, loo] of rows) {
    const tr = document.createElement("tr");
    for (const [index, value] of [name, train, test, loo].entries()) {
      const cell = document.createElement("td");
      cell.textContent = index === 0 ? value : fmt(value, index === 3 && name === "R²" ? 3 : 2);
      tr.appendChild(cell);
    }
    body.appendChild(tr);
  }

  const first = data.loss[0];
  const last = data.loss[data.loss.length - 1];
  const step100 = data.loss.reduce((best, item) =>
    Math.abs(item.epoch - 100) < Math.abs(best.epoch - 100) ? item : best
  );
  $("#loss-caption").textContent =
    `从 ${fmt(first.rmse, 0)} 万元降到 ${fmt(last.rmse, 1)} 万元；第 ${step100.epoch} 步后基本稳定，已接近闭式解。`;
}

/* ---------- 主图：散点 + 回归线 + 预测区间 ---------- */

function renderChart() {
  const svg = $("#chart");
  if (!svg || !state.data) return;
  clear(svg);
  const data = state.data;
  const W = 760, H = 430;
  const m = { left: 58, right: 24, top: 18, bottom: 46 };
  const w = W - m.left - m.right;
  const h = H - m.top - m.bottom;
  const x0 = 30, x1 = 165;
  const y0 = 0;
  const y1 = data.config.clean ? 380 : 650;
  const sx = (v) => m.left + ((v - x0) / (x1 - x0)) * w;
  const sy = (v) => m.top + h - ((v - y0) / (y1 - y0)) * h;

  const defs = node("defs", {}, svg);
  const clip = node("clipPath", { id: "plot-clip" }, defs);
  node("rect", { x: m.left, y: m.top, width: w, height: h }, clip);

  const yTicks = data.config.clean ? [0, 100, 200, 300] : [0, 150, 300, 450, 600];
  const xTicks = [40, 60, 80, 100, 120, 140, 160];

  for (const tick of yTicks) {
    node("line", { x1: m.left, x2: m.left + w, y1: sy(tick), y2: sy(tick), class: "svg-grid" }, svg);
    text(svg, m.left - 9, sy(tick) + 3, String(tick), { class: "svg-tick", "text-anchor": "end" });
  }
  for (const tick of xTicks) {
    node("line", { x1: sx(tick), x2: sx(tick), y1: m.top, y2: m.top + h, class: "svg-grid" }, svg);
    text(svg, sx(tick), m.top + h + 18, String(tick), { class: "svg-tick", "text-anchor": "middle" });
  }
  node("line", { x1: m.left, x2: m.left + w, y1: m.top + h, y2: m.top + h, class: "svg-axis" }, svg);
  node("line", { x1: m.left, x2: m.left, y1: m.top, y2: m.top + h, class: "svg-axis" }, svg);

  text(svg, m.left + w / 2, H - 9, "面积 / ㎡", { class: "svg-label", "text-anchor": "middle" });
  text(svg, 14, m.top + h / 2, "成交总价 / 万元", {
    class: "svg-label",
    "text-anchor": "middle",
    transform: `rotate(-90 14 ${m.top + h / 2})`,
  });

  const plot = node("g", { "clip-path": "url(#plot-clip)" }, svg);

  // 90% 预测区间带
  const band = data.band;
  let bandPath = band
    .map((b, i) => `${i ? "L" : "M"} ${sx(b.area).toFixed(1)} ${sy(b.upper).toFixed(1)}`)
    .join(" ");
  bandPath += " " + band
    .slice()
    .reverse()
    .map((b) => `L ${sx(b.area).toFixed(1)} ${sy(b.lower).toFixed(1)}`)
    .join(" ");
  bandPath += " Z";
  node("path", { d: bandPath, fill: "rgba(31,122,108,0.11)", stroke: "none" }, plot);

  // 回归线
  node("line", {
    x1: sx(35), y1: sy(data.model.slope * 35 + data.model.intercept),
    x2: sx(160), y2: sy(data.model.slope * 160 + data.model.intercept),
    stroke: COLORS.teal, "stroke-width": 2.4, "stroke-linecap": "round",
  }, plot);

  // 数据点
  for (const point of data.points) {
    if (point.typo) {
      node("circle", {
        cx: sx(point.area), cy: sy(point.price), r: 7.5,
        fill: "rgba(223,85,49,0.12)", stroke: COLORS.coral, "stroke-width": 1.5,
      }, plot);
      node("line", {
        x1: sx(point.area) - 4.5, y1: sy(point.price) - 4.5,
        x2: sx(point.area) + 4.5, y2: sy(point.price) + 4.5,
        stroke: COLORS.coral, "stroke-width": 2,
      }, plot);
      node("line", {
        x1: sx(point.area) - 4.5, y1: sy(point.price) + 4.5,
        x2: sx(point.area) + 4.5, y2: sy(point.price) - 4.5,
        stroke: COLORS.coral, "stroke-width": 2,
      }, plot);
    } else {
      node("circle", {
        cx: sx(point.area), cy: sy(point.price), r: point.split === "test" ? 4.8 : 4.2,
        fill: point.split === "test" ? COLORS.coral : COLORS.blue,
        stroke: COLORS.paper, "stroke-width": 1.1, opacity: 0.92,
      }, plot);
    }
    if (point.imputed) {
      node("circle", {
        cx: sx(point.area), cy: sy(point.price), r: 8,
        fill: "none", stroke: COLORS.purple, "stroke-width": 1.4, "stroke-dasharray": "2 2",
      }, plot);
    }
    const title = node("title", {}, plot);
    title.textContent = `${fmt(point.area, 1)} ㎡ · ${fmt(point.price, 1)} 万元 · ${point.split === "train" ? "训练" : "测试"}${point.typo ? " · 异常值" : ""}${point.imputed ? " · 中位数填补" : ""}`;
  }

  // 当前查询点
  const p = predictLocal(state.area);
  const qx = sx(state.area);
  const qy = sy(p.estimate);
  node("line", {
    x1: qx, x2: qx, y1: sy(0), y2: qy,
    stroke: COLORS.teal, "stroke-width": 1.2, "stroke-dasharray": "5 5",
  }, plot);
  node("circle", { cx: qx, cy: qy, r: 7, fill: COLORS.teal, stroke: COLORS.paper, "stroke-width": 2 }, plot);

  const label = `${fmt(state.area, 0)} ㎡ · ${fmt(p.estimate, 1)} 万`;
  const boxWidth = label.length * 6.2 + 18;
  let lx = qx + 13;
  if (lx + boxWidth > m.left + w - 2) lx = qx - boxWidth - 13;
  const ly = Math.max(m.top + 4, qy - 34);
  node("rect", { x: lx, y: ly, width: boxWidth, height: 23, rx: 6, fill: COLORS.ink }, svg);
  text(svg, lx + 9, ly + 15.5, label, { fill: "#fffdf8", "font-family": "Microsoft YaHei, sans-serif", "font-size": 10 });

  // 方程标注
  text(svg, m.left + 8, m.top + 15, data.model.equation, {
    fill: COLORS.teal, "font-family": "Consolas, monospace", "font-size": 9.5,
  });

  if (!data.config.clean) {
    const typo = data.points.find((point) => point.typo);
    if (typo) {
      const tx = sx(typo.area);
      const ty = sy(typo.price);
      text(svg, tx + 10, Math.min(m.top + h - 8, ty + 4), "610 万", {
        fill: COLORS.coral, "font-family": "Microsoft YaHei, sans-serif", "font-size": 9.5,
        "font-weight": 700,
      });
    }
  }
}

/* ---------- 小散点 ---------- */

function renderSpark() {
  const svg = $("#spark");
  if (!svg || !state.data) return;
  clear(svg);
  const data = state.data;
  const W = 340, H = 86;
  const x0 = 30, x1 = 165;
  const y0 = 0;
  const y1 = data.points.some((p) => p.typo) ? 650 : 380;
  const sx = (v) => 4 + ((v - x0) / (x1 - x0)) * (W - 8);
  const sy = (v) => H - 6 - ((v - y0) / (y1 - y0)) * (H - 12);

  for (const point of data.points) {
    node("circle", {
      cx: sx(point.area), cy: sy(point.price), r: point.typo ? 2.6 : 1.7,
      fill: point.typo ? COLORS.coral : point.split === "test" ? "#f0a58f" : "#86b7c9",
      opacity: 0.85,
    }, svg);
  }
  node("line", {
    x1: sx(35), y1: sy(data.model.slope * 35 + data.model.intercept),
    x2: sx(160), y2: sy(data.model.slope * 160 + data.model.intercept),
    stroke: COLORS.gold, "stroke-width": 1.4, opacity: 0.9,
  }, svg);
}

/* ---------- 损失曲线 ---------- */

function renderLoss() {
  const svg = $("#loss-chart");
  if (!svg || !state.data) return;
  clear(svg);
  const data = state.data;
  const W = 760, H = 280;
  const m = { left: 54, right: 20, top: 18, bottom: 40 };
  const w = W - m.left - m.right;
  const h = H - m.top - m.bottom;
  const maxEpoch = data.config.epochs;
  const sx = (v) => m.left + (v / maxEpoch) * w;
  const logMin = 0.7, logMax = 2.6;
  const sy = (v) => m.top + h - ((Math.log10(Math.max(v, 0.1)) - logMin) / (logMax - logMin)) * h;

  const ticks = [1, 5, 10, 25, 50, 100, 250];
  for (const tick of ticks) {
    const y = sy(tick);
    if (y < m.top || y > m.top + h) continue;
    node("line", { x1: m.left, x2: m.left + w, y1: y, y2: y, class: "svg-grid" }, svg);
    text(svg, m.left - 9, y + 3, String(tick), { class: "svg-tick", "text-anchor": "end" });
  }
  for (const epoch of [0, 100, 200, 300, 400, 500]) {
    text(svg, sx(epoch), m.top + h + 17, String(epoch), { class: "svg-tick", "text-anchor": "middle" });
  }
  node("line", { x1: m.left, x2: m.left + w, y1: m.top + h, y2: m.top + h, class: "svg-axis" }, svg);
  text(svg, m.left + w / 2, H - 8, "迭代步数 / epoch", { class: "svg-label", "text-anchor": "middle" });
  text(svg, 14, m.top + h / 2, "RMSE / 万元（对数轴）", {
    class: "svg-label", "text-anchor": "middle",
    transform: `rotate(-90 14 ${m.top + h / 2})`,
  });

  const defs = node("defs", {}, svg);
  const clip = node("clipPath", { id: "loss-clip" }, defs);
  node("rect", { x: m.left, y: m.top, width: w, height: h }, clip);
  const plot = node("g", { "clip-path": "url(#loss-clip)" }, svg);

  const path = data.loss.map((point, index) =>
    `${index ? "L" : "M"} ${sx(point.epoch).toFixed(1)} ${sy(point.rmse).toFixed(1)}`
  ).join(" ");
  node("path", { d: path, fill: "none", stroke: COLORS.teal, "stroke-width": 2.2 }, plot);

  const step100 = data.loss.reduce((best, point) =>
    Math.abs(point.epoch - 100) < Math.abs(best.epoch - 100) ? point : best
  );
  node("line", {
    x1: sx(100), x2: sx(100), y1: m.top, y2: m.top + h,
    stroke: COLORS.coral, "stroke-width": 1, "stroke-dasharray": "4 4",
  }, svg);
  node("circle", { cx: sx(step100.epoch), cy: sy(step100.rmse), r: 4.5, fill: COLORS.coral }, svg);
  text(svg, sx(100) + 8, m.top + 14, `第 ${step100.epoch} 步 · ${fmt(step100.rmse, 1)} 万`, {
    fill: COLORS.coral, "font-family": "Microsoft YaHei, sans-serif", "font-size": 9.5, "font-weight": 700,
  });

  const last = data.loss[data.loss.length - 1];
  text(svg, m.left + w - 6, sy(last.rmse) - 8, `收敛到 ${fmt(last.rmse, 1)} 万`, {
    class: "svg-note", "text-anchor": "end",
  });
}

/* ---------- 残差图 ---------- */

function renderResidual() {
  const svg = $("#resid-chart");
  if (!svg || !state.data) return;
  clear(svg);
  const data = state.data;
  const W = 520, H = 300;
  const m = { left: 45, right: 18, top: 18, bottom: 38 };
  const w = W - m.left - m.right;
  const h = H - m.top - m.bottom;
  const maxAbs = Math.max(30, Math.ceil(Math.max(...data.residuals.map((r) => Math.abs(r.residual))) / 10) * 10);
  const yMax = maxAbs;
  const xMax = 400;
  const sx = (v) => m.left + (v / xMax) * w;
  const sy = (v) => m.top + h / 2 - (v / yMax) * (h / 2);

  for (let i = -2; i <= 2; i++) {
    const value = (yMax / 2) * i;
    if (Math.abs(value) > yMax) continue;
    node("line", { x1: m.left, x2: m.left + w, y1: sy(value), y2: sy(value), class: "svg-grid" }, svg);
    text(svg, m.left - 8, sy(value) + 3, fmt(value, 0), { class: "svg-tick", "text-anchor": "end" });
  }
  for (const tick of [0, 100, 200, 300, 400]) {
    text(svg, sx(tick), m.top + h + 16, String(tick), { class: "svg-tick", "text-anchor": "middle" });
  }
  node("line", { x1: m.left, x2: m.left + w, y1: sy(0), y2: sy(0), stroke: "rgba(20,33,29,0.35)", "stroke-width": 1.2 }, svg);
  node("line", { x1: m.left, x2: m.left + w, y1: m.top + h, y2: m.top + h, class: "svg-axis" }, svg);
  text(svg, m.left + w / 2, H - 7, "预测价 / 万元", { class: "svg-label", "text-anchor": "middle" });
  text(svg, 13, m.top + h / 2, "残差 / 万元", {
    class: "svg-label", "text-anchor": "middle",
    transform: `rotate(-90 13 ${m.top + h / 2})`,
  });

  const defs = node("defs", {}, svg);
  const clip = node("clipPath", { id: "resid-clip" }, defs);
  node("rect", { x: m.left, y: m.top, width: w, height: h }, clip);
  const plot = node("g", { "clip-path": "url(#resid-clip)" }, svg);

  for (const row of data.residuals) {
    node("circle", {
      cx: sx(row.predicted), cy: sy(row.residual), r: row.typo ? 5 : 3.4,
      fill: row.typo ? COLORS.coral : row.split === "test" ? COLORS.coral : COLORS.blue,
      opacity: 0.82, stroke: COLORS.paper, "stroke-width": 0.8,
    }, plot);
  }
  if (maxAbs > 100) {
    text(svg, m.left + 6, m.top + 12, "纵轴被 1 个异常点拉大", {
      fill: COLORS.coral, "font-family": "Microsoft YaHei, sans-serif", "font-size": 9,
    });
  }
}

/* ---------- 对照实验 ---------- */

function renderCompare() {
  if (!state.data) return;
  const rows = state.data.comparison;
  const tbody = $("#compare-table tbody");
  tbody.innerHTML = "";
  for (const row of rows) {
    const tr = document.createElement("tr");
    if (!row.clean) tr.classList.add("highlight");
    const values = [
      row.label, fmt(row.slope, 4), fmt(row.intercept, 2), fmt(row.pred_96, 1),
      fmt(row.train_rmse, 1), fmt(row.test_rmse, 1), fmt(row.loocv_rmse, 1),
    ];
    values.forEach((value, index) => {
      const td = document.createElement("td");
      td.textContent = value;
      if (index > 0) td.className = "num";
      tr.appendChild(td);
    });
    tbody.appendChild(tr);
  }

  const clean = rows.find((row) => row.clean && row.impute === "median");
  const dirty = rows.find((row) => !row.clean && row.impute === "median");
  if (clean && dirty) {
    const callout = document.querySelector(".callout b");
    if (callout) callout.textContent = `${fmt(clean.pred_96, 1)} 万 → ${fmt(dirty.pred_96, 1)} 万`;
    const diff = dirty.pred_96 - clean.pred_96;
    const p = document.querySelector(".callout p");
    if (p) p.textContent = `同一个 96 ㎡，只因为一条 610 万的错误挂牌，估价被抬高 ${fmt(Math.abs(diff), 1)} 万元。`;
  }
  renderCompareChart(clean, dirty);
}

function renderCompareChart(clean, dirty) {
  const svg = $("#compare-chart");
  clear(svg);
  if (!clean || !dirty) return;
  const W = 520, H = 300;
  const m = { left: 44, right: 16, top: 44, bottom: 38 };
  const w = W - m.left - m.right;
  const h = H - m.top - m.bottom;
  const groups = [
    { label: "测试 RMSE", clean: clean.test_rmse, dirty: dirty.test_rmse },
    { label: "LOOCV", clean: clean.loocv_rmse, dirty: dirty.loocv_rmse },
    { label: "5 折 CV", clean: clean.cv5_rmse, dirty: dirty.cv5_rmse },
  ];
  const maxValue = Math.max(...groups.flatMap((g) => [g.clean, g.dirty]));
  const yMax = Math.ceil(maxValue / 20) * 20 || 80;
  const sy = (v) => m.top + h - (v / yMax) * h;
  const groupWidth = w / groups.length;
  const barWidth = 24;

  for (let i = 0; i <= 4; i++) {
    const value = (yMax / 4) * i;
    node("line", { x1: m.left, x2: m.left + w, y1: sy(value), y2: sy(value), class: "svg-grid" }, svg);
    text(svg, m.left - 8, sy(value) + 3, fmt(value, 0), { class: "svg-tick", "text-anchor": "end" });
  }
  node("line", { x1: m.left, x2: m.left + w, y1: m.top + h, y2: m.top + h, class: "svg-axis" }, svg);

  groups.forEach((group, index) => {
    const center = m.left + groupWidth * (index + 0.5);
    const values = [
      { value: group.clean, color: COLORS.teal, x: center - barWidth - 3 },
      { value: group.dirty, color: COLORS.coral, x: center + 3 },
    ];
    for (const item of values) {
      const y = sy(item.value);
      node("rect", { x: item.x, y, width: barWidth, height: Math.max(2, m.top + h - y), rx: 3, fill: item.color, opacity: 0.9 }, svg);
      text(svg, item.x + barWidth / 2, y - 5, fmt(item.value, 1), {
        class: "svg-tick", "text-anchor": "middle", "font-size": 8,
      });
    }
    text(svg, center, m.top + h + 17, group.label, { class: "svg-label", "text-anchor": "middle" });
  });

  // 图例
  node("rect", { x: m.left, y: 14, width: 10, height: 10, rx: 2, fill: COLORS.teal }, svg);
  text(svg, m.left + 15, 23, "剔除异常值", { class: "svg-note" });
  node("rect", { x: m.left + 90, y: 14, width: 10, height: 10, rx: 2, fill: COLORS.coral }, svg);
  text(svg, m.left + 105, 23, "保留异常值", { class: "svg-note" });
}

/* ---------- 初始化 ---------- */

function bind() {
  $("#area-range").addEventListener("input", (event) => updateArea(event.target.value));
  $("#area").addEventListener("input", (event) => {
    if (event.target.value === "") return;
    updateArea(event.target.value);
  });
  $("#area").addEventListener("change", (event) => {
    event.target.value = String(state.area);
  });
  $("#clean").addEventListener("change", (event) => {
    state.clean = event.target.checked;
    loadData();
  });
  $("#impute").addEventListener("change", (event) => {
    state.impute = event.target.value;
    loadData();
  });
  $("#reset").addEventListener("click", () => updateArea(96));

  for (const element of document.querySelectorAll("#repo-link, #footer-repo")) {
    element.href = REPO_URL;
  }
}

bind();
loadData();
