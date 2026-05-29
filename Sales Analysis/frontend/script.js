/* ═══════════════════════════════════════════
   Sales Intelligence Dashboard — script.js
═══════════════════════════════════════════ */

const BASE = "http://127.0.0.1:5000";

/* ── Date stamp ── */
document.getElementById("currentDate").textContent =
  new Date().toLocaleDateString("en-US", { weekday:"long", year:"numeric", month:"long", day:"numeric" });

/* ── Shared Chart.js theme ── */
const COLORS = {
  gold:   "#c4a052",
  goldLt: "#e2c47a",
  ice:    "#7eb8ff",
  iceLt:  "#b8d9ff",
  mint:   "#4dd6a3",
  rose:   "#f97b7b",
  violet: "#b48bff",
  border: "rgba(255,255,255,0.06)",
  text:   "#7a8599",
};

const PALETTE = [
  "#7eb8ff","#c4a052","#4dd6a3","#f97b7b","#b48bff","#f4a344",
  "#5dd4e8","#e8865d","#82e8b4","#e85d8d"
];

Chart.defaults.color = COLORS.text;
Chart.defaults.borderColor = COLORS.border;
Chart.defaults.font.family = "'DM Sans', sans-serif";

const baseGrid = {
  color: "rgba(255,255,255,0.04)",
  drawBorder: false,
};

const baseTick = { color: COLORS.text, font: { size: 11 }, padding: 6 };

const baseScales = {
  x: { grid: baseGrid, ticks: baseTick },
  y: { grid: baseGrid, ticks: baseTick },
};

const baseTooltip = {
  backgroundColor: "#0f1629",
  borderColor: "rgba(196,160,82,0.3)",
  borderWidth: 1,
  padding: 14,
  titleColor: "#eef1f8",
  bodyColor: "#7a8599",
  titleFont: { size: 13, weight: "600" },
  bodyFont: { size: 12 },
  callbacks: {},
};

const baseLegend = {
  display: false, // we use custom HTML legends
};

function lineOpts(extra = {}) {
  return {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 900, easing: "easeOutQuart" },
    plugins: { legend: baseLegend, tooltip: { ...baseTooltip } },
    scales: baseScales,
    elements: { point: { radius: 0, hoverRadius: 5 } },
    ...extra,
  };
}

function barOpts(extra = {}) {
  return {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 700, easing: "easeOutQuart" },
    plugins: { legend: baseLegend, tooltip: { ...baseTooltip } },
    scales: baseScales,
    borderRadius: 4,
    ...extra,
  };
}

/* ── Gradient helper ── */
function makeGradient(ctx, color, alpha = 0.18) {
  const g = ctx.createLinearGradient(0, 0, 0, 320);
  g.addColorStop(0, color.replace(")", `,${alpha})`).replace("rgb", "rgba").replace("#", "rgba(").replace("rgba(#", "rgba(") );
  g.addColorStop(1, "transparent");
  // simpler approach:
  const hex = color;
  const r = parseInt(hex.slice(1,3),16);
  const gr2 = parseInt(hex.slice(3,5),16);
  const b = parseInt(hex.slice(5,7),16);
  const g2 = ctx.createLinearGradient(0, 0, 0, 320);
  g2.addColorStop(0, `rgba(${r},${gr2},${b},${alpha})`);
  g2.addColorStop(1, `rgba(${r},${gr2},${b},0)`);
  return g2;
}

/* ═══════════════════════════════════════════
   Hero: Sales + Forecast + Anomalies
═══════════════════════════════════════════ */
Promise.all([
  fetch(`${BASE}/sales`).then(r => r.json()),
  fetch(`${BASE}/forecast`).then(r => r.json()),
  fetch(`${BASE}/anomalies`).then(r => r.json()),
]).then(([salesData, forecastData, anomalyData]) => {
  const salesLabels  = salesData.map(d => d["Order Date"]);
  const sales        = salesData.map(d => d["Sales"]);
  const forecastLabels = forecastData.map(d => d["ds"]);
  const forecastVals   = forecastData.map(d => d["yhat"]);

  const labels = [...salesLabels, ...forecastLabels];
  const total  = sales.reduce((a, b) => a + b, 0);
  const avg    = total / sales.length;

  document.getElementById("total").textContent = "$" + fmtNum(total);
  document.getElementById("avg").textContent   = "$" + fmtNum(avg);

  /* anomaly points */
  const anomalyPoints = new Array(labels.length).fill(null);
  anomalyData.forEach(a => {
    const idx = salesLabels.indexOf(a.Month);
    if (idx !== -1) anomalyPoints[idx] = sales[idx];
  });

  /* build datasets */
  const historicalFull = [...sales, forecastVals[0], ...new Array(forecastVals.length - 1).fill(null)];
  const forecastFull   = [...new Array(sales.length - 1).fill(null), sales[sales.length - 1], ...forecastVals];

  const ctx = document.getElementById("salesChart").getContext("2d");
  const iceGrad = makeGradient(ctx, "#7eb8ff", 0.15);
  const goldGrad = makeGradient(ctx, "#c4a052", 0.12);

  new Chart(ctx, {
    type: "line",
    data: {
      labels,
      datasets: [
        {
          label: "Historical",
          data: historicalFull,
          borderColor: COLORS.ice,
          borderWidth: 2.5,
          backgroundColor: iceGrad,
          fill: true,
          tension: 0.35,
          pointRadius: 0,
          pointHoverRadius: 5,
          pointHoverBackgroundColor: COLORS.ice,
        },
        {
          label: "Forecast",
          data: forecastFull,
          borderColor: COLORS.gold,
          borderWidth: 2.5,
          borderDash: [6, 5],
          backgroundColor: goldGrad,
          fill: true,
          tension: 0.35,
          pointRadius: 0,
          pointHoverRadius: 5,
          pointHoverBackgroundColor: COLORS.gold,
        },
        {
          label: "Anomaly",
          data: anomalyPoints,
          pointRadius: 7,
          pointHoverRadius: 9,
          pointBackgroundColor: COLORS.mint,
          pointBorderColor: "#090d1a",
          pointBorderWidth: 2,
          showLine: false,
        },
      ],
    },
    options: {
      ...lineOpts(),
      plugins: {
        legend: { display: false },
        tooltip: {
          ...baseTooltip,
          callbacks: {
            label: ctx => {
              const v = ctx.parsed.y;
              return v != null ? ` $${fmtNum(v)}` : null;
            },
          },
        },
      },
    },
  });

  /* Anomaly text */
  const alertEl = document.getElementById("anomalyText");
  if (alertEl) {
    alertEl.textContent = anomalyData.length === 0
      ? "✓  No significant anomalies detected in historical data."
      : "⚠  " + anomalyData.map(a => `${a.Type} in ${a.Month}`).join("  ·  ");
  }
});

/* ═══════════════════════════════════════════
   KPI extras: Profit + Margin
═══════════════════════════════════════════ */
fetch(`${BASE}/kpi-health`)
  .then(r => r.json())
  .then(data => {
    const tp  = data["Total Profit"];
    const ts  = data["Total Sales"];
    const mg  = ((tp / ts) * 100).toFixed(1);
    const score = data["Health Score"];

    document.getElementById("totalProfit").textContent = "$" + fmtNum(tp);
    document.getElementById("margin").textContent = mg + "%";

    const el = document.getElementById("healthScore");
    el.textContent = score;
    el.style.color = score === "Good" ? "#4dd6a3" : score === "Moderate" ? "#f4a344" : "#f97b7b";
  });

/* ═══════════════════════════════════════════
   Growth Rate
═══════════════════════════════════════════ */
fetch(`${BASE}/growth`)
  .then(r => r.json())
  .then(data => {
    const ctx = document.getElementById("growthChart").getContext("2d");
    new Chart(ctx, {
      type: "line",
      data: {
        labels: data.map(d => d["Month"]),
        datasets: [{
          data: data.map(d => d["Growth %"]),
          borderColor: COLORS.violet,
          backgroundColor: makeGradient(ctx, "#b48bff", 0.12),
          fill: true,
          tension: 0.35,
          pointRadius: 0,
          borderWidth: 2,
        }],
      },
      options: {
        ...lineOpts(),
        plugins: {
          legend: { display: false },
          tooltip: {
            ...baseTooltip,
            callbacks: { label: c => ` ${c.parsed.y.toFixed(1)}%` },
          },
        },
        scales: {
          ...baseScales,
          y: { ...baseScales.y, ticks: { ...baseTick, callback: v => v.toFixed(0) + "%" } },
        },
      },
    });
  });

/* ═══════════════════════════════════════════
   Segment Pie
═══════════════════════════════════════════ */
fetch(`${BASE}/segment`)
  .then(r => r.json())
  .then(data => {
    new Chart(document.getElementById("categoryChart"), {
      type: "doughnut",
      data: {
        labels: data.map(d => d.Segment),
        datasets: [{
          data: data.map(d => d.Sales),
          backgroundColor: [COLORS.ice, COLORS.gold, COLORS.mint],
          borderColor: "#0f1629",
          borderWidth: 3,
          hoverOffset: 6,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "62%",
        animation: { duration: 800 },
        plugins: {
          legend: {
            display: true,
            position: "bottom",
            labels: {
              color: COLORS.text,
              font: { size: 12 },
              padding: 16,
              usePointStyle: true,
              pointStyleWidth: 8,
            },
          },
          tooltip: {
            ...baseTooltip,
            callbacks: { label: c => ` $${fmtNum(c.parsed)}` },
          },
        },
      },
    });
  });

/* ═══════════════════════════════════════════
   Region Health
═══════════════════════════════════════════ */
fetch(`${BASE}/region-health`)
  .then(r => r.json())
  .then(data => {
    new Chart(document.getElementById("regionChart"), {
      type: "bar",
      data: {
        labels: data.map(d => d.Region),
        datasets: [{
          data: data.map(d => d.Profit),
          backgroundColor: data.map(d => d.Health === "Risk" ? COLORS.rose : COLORS.mint),
          borderRadius: 6,
        }],
      },
      options: {
        ...barOpts(),
        plugins: {
          legend: { display: false },
          tooltip: {
            ...baseTooltip,
            callbacks: { label: c => ` $${fmtNum(c.parsed.y)}` },
          },
        },
        scales: {
          ...baseScales,
          y: { ...baseScales.y, ticks: { ...baseTick, callback: v => "$" + fmtNum(v) } },
        },
      },
    });
  });

/* ═══════════════════════════════════════════
   Monthly Profit
═══════════════════════════════════════════ */
fetch(`${BASE}/profit`)
  .then(r => r.json())
  .then(data => {
    const ctx = document.getElementById("profitChart").getContext("2d");
    const vals = data.map(d => d.Profit);
    new Chart(ctx, {
      type: "line",
      data: {
        labels: data.map(d => d["Order Date"]),
        datasets: [{
          data: vals,
          borderColor: COLORS.mint,
          backgroundColor: makeGradient(ctx, "#4dd6a3", 0.14),
          fill: true,
          tension: 0.35,
          pointRadius: 0,
          borderWidth: 2,
          segment: {
            borderColor: ctx => ctx.p0.parsed.y < 0 ? COLORS.rose : COLORS.mint,
          },
        }],
      },
      options: {
        ...lineOpts(),
        plugins: {
          legend: { display: false },
          tooltip: {
            ...baseTooltip,
            callbacks: { label: c => ` $${fmtNum(c.parsed.y)}` },
          },
        },
      },
    });
  });

/* ═══════════════════════════════════════════
   City + State
═══════════════════════════════════════════ */
function makeBarChart(url, elementId, labelKey, valueKey) {
  fetch(`${BASE}${url}`)
    .then(r => r.json())
    .then(data => {
      new Chart(document.getElementById(elementId), {
        type: "bar",
        data: {
          labels: data.map(d => d[labelKey]),
          datasets: [{
            data: data.map(d => d[valueKey]),
            backgroundColor: PALETTE.map(c => c + "bb"),
            hoverBackgroundColor: PALETTE,
            borderRadius: 5,
          }],
        },
        options: {
          ...barOpts(),
          indexAxis: "y",
          plugins: {
            legend: { display: false },
            tooltip: {
              ...baseTooltip,
              callbacks: { label: c => ` $${fmtNum(c.parsed.x)}` },
            },
          },
          scales: {
            x: { grid: baseGrid, ticks: { ...baseTick, callback: v => "$" + fmtK(v) } },
            y: { grid: { display: false }, ticks: { ...baseTick, font: { size: 10 } } },
          },
        },
      });
    });
}

makeBarChart("/city",  "cityChart",  "City",  "Sales");
makeBarChart("/state", "stateChart", "State", "Sales");

/* ═══════════════════════════════════════════
   Tables
═══════════════════════════════════════════ */
fetch(`${BASE}/top-customers`)
  .then(r => r.json())
  .then(data => {
    const tbody = document.querySelector("#customersTable tbody");
    data.forEach((row, i) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td><span class="rank">${i + 1}</span></td>
        <td>${row["Customer Name"]}</td>
        <td>${row.Segment}</td>
        <td>$${fmtNum(row.Sales)}</td>
      `;
      tbody.appendChild(tr);
    });
  });

fetch(`${BASE}/top-products`)
  .then(r => r.json())
  .then(data => {
    const tbody = document.querySelector("#productsTable tbody");
    data.forEach((row, i) => {
      const tr = document.createElement("tr");
      const name = row["Product Name"].length > 30
        ? row["Product Name"].slice(0, 30) + "…"
        : row["Product Name"];
      tr.innerHTML = `
        <td><span class="rank">${i + 1}</span></td>
        <td title="${row["Product Name"]}">${name}</td>
        <td>${row.Category}</td>
        <td>${row.Quantity}</td>
      `;
      tbody.appendChild(tr);
    });
  });

/* ═══════════════════════════════════════════
   Insights
═══════════════════════════════════════════ */
fetch(`${BASE}/insights`)
  .then(r => r.json())
  .then(data => {
    const el = document.getElementById("insightText");
    if (el) el.textContent = data.insight;
  });

/* ═══════════════════════════════════════════
   KPI card navigation
═══════════════════════════════════════════ */
let latestMonth = null;

fetch(`${BASE}/sales`)
  .then(r => r.json())
  .then(data => {
    if (data.length > 0) latestMonth = data[data.length - 1]["Order Date"];
  });

document.getElementById("totalCard")?.addEventListener("click", () => {
  window.location.href = "viewer.html?mode=all";
});

document.getElementById("avgCard")?.addEventListener("click", () => {
  if (latestMonth) window.location.href = `viewer.html?mode=month&value=${latestMonth}`;
});

/* ═══════════════════════════════════════════
   Helpers
═══════════════════════════════════════════ */
function fmtNum(n) {
  return Math.abs(n) >= 1_000_000
    ? (n / 1_000_000).toFixed(1) + "M"
    : Math.abs(n) >= 1_000
    ? (n / 1_000).toFixed(1) + "K"
    : n.toFixed(0);
}

function fmtK(n) {
  return Math.abs(n) >= 1_000 ? (n / 1_000).toFixed(0) + "K" : n.toFixed(0);
}