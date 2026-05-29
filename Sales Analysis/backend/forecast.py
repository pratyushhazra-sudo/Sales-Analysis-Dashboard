"""
run_forecast.py — Prophet Sales Forecast → dashboard.html + report.html
=========================================================================
Run this script from your backend/ directory.

Requirements:
    pip install prophet pandas

Usage:
    python run_forecast.py
    python run_forecast.py --periods 12
    python run_forecast.py --csv "Sample - Superstore.csv" \
                           --dashboard ../frontend/dashboard.html \
                           --report    ../frontend/report.html
"""

import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd


# ── CLI args ──────────────────────────────────────────────────────────────────
parser = argparse.ArgumentParser(description="Run Prophet and bake forecast into both HTML files")
parser.add_argument("--periods",   type=int, default=12,
                    help="Months to forecast (default: 12)")
parser.add_argument("--csv",       type=str, default="Sample - Superstore.csv",
                    help="Path to the Superstore CSV")
parser.add_argument("--dashboard", type=str, default="../frontend/dashboard.html",
                    help="Path to dashboard.html")
parser.add_argument("--report",    type=str, default="../frontend/report.html",
                    help="Path to report.html")
parser.add_argument("--encoding",  type=str, default="latin1",
                    help="CSV encoding (default: latin1)")
args = parser.parse_args()


# ── 1. Load & aggregate ───────────────────────────────────────────────────────
print(f"[1/5] Loading {args.csv} …")
try:
    df = pd.read_csv(args.csv, encoding=args.encoding)
except FileNotFoundError:
    sys.exit(f"❌  CSV not found: {args.csv}\n"
             f"    Run from backend/ or pass --csv <path>")

df["Order Date"] = pd.to_datetime(df["Order Date"], dayfirst=False)
df["month"] = df["Order Date"].dt.to_period("M").dt.to_timestamp()

monthly_sales  = df.groupby("month")["Sales"].sum().reset_index()
monthly_profit = df.groupby("month")["Profit"].sum().reset_index()
monthly_sales.columns  = ["ds", "y"]
monthly_profit.columns = ["ds", "y"]

print(f"    {len(monthly_sales)} months  "
      f"({monthly_sales.ds.min().strftime('%Y-%m')} → {monthly_sales.ds.max().strftime('%Y-%m')})")


# ── 2. Fit Prophet ────────────────────────────────────────────────────────────
print("[2/5] Fitting Prophet models …")
try:
    from prophet import Prophet
except ImportError:
    sys.exit("❌  Prophet not installed.\n    Run:  pip install prophet")

def fit(series, periods, mode="multiplicative"):
    m = Prophet(
        yearly_seasonality=True,
        weekly_seasonality=False,
        daily_seasonality=False,
        seasonality_mode=mode,
        changepoint_prior_scale=0.15,
        interval_width=0.80,
    )
    m.fit(series)
    future = m.make_future_dataframe(periods=periods, freq="MS")
    return m.predict(future)

fc_sales  = fit(monthly_sales,  args.periods, mode="multiplicative")
fc_profit = fit(monthly_profit, args.periods, mode="additive")
print(f"    Prophet fit complete — {args.periods} months forecast")


# ── 3. Extract future-only rows ───────────────────────────────────────────────
print("[3/5] Extracting predictions …")
cutoff = monthly_sales["ds"].max()

def future_list(fc, cutoff):
    rows = fc[fc["ds"] > cutoff]
    return [
        {
            "ds":         row.ds.strftime("%Y-%m"),
            "yhat":       round(max(0, row.yhat),       2),
            "yhat_lower": round(max(0, row.yhat_lower), 2),
            "yhat_upper": round(max(0, row.yhat_upper), 2),
        }
        for _, row in rows.iterrows()
    ]

sales_fc  = future_list(fc_sales,  cutoff)
profit_fc = future_list(fc_profit, cutoff)

print(f"    Sales  forecast months: {[r['ds'] for r in sales_fc]}")
print(f"    Profit forecast months: {[r['ds'] for r in profit_fc]}")


# ── 4. Build JS constants block ───────────────────────────────────────────────
print("[4/5] Building JS constants …")

forecast_js_block = (
    f"const PROPHET_SALES  = {json.dumps(sales_fc)};\n"
    f"const PROPHET_PROFIT = {json.dumps(profit_fc)};\n"
    f'const FORECAST_MODEL = "prophet";'
)

# Stub pattern used in report.html — replaced with real values
report_stub_block = (
    "var PROPHET_SALES  = [];\n"
    "var PROPHET_PROFIT = [];\n"
    'var FORECAST_MODEL = "linear";'
)

report_filled_block = (
    f"var PROPHET_SALES  = {json.dumps(sales_fc)};\n"
    f"var PROPHET_PROFIT = {json.dumps(profit_fc)};\n"
    f'var FORECAST_MODEL = "prophet";'
)

# New hero chart JS for dashboard.html (uses PROPHET_SALES + confidence band)
new_hero_chart = r"""/* 1. Hero — Sales + Prophet Forecast + Anomalies */
(()=>{
  const ctx=document.getElementById("salesChart").getContext("2d");
  const labels=DATA.sales.map(d=>d["Order Date"]);
  const sales=DATA.sales.map(d=>d.Sales);
  const n=sales.length;

  const fLabels = PROPHET_SALES.map(d=>d.ds);
  const fVals   = PROPHET_SALES.map(d=>d.yhat);
  const fLower  = PROPHET_SALES.map(d=>d.yhat_lower);
  const fUpper  = PROPHET_SALES.map(d=>d.yhat_upper);

  const allLabels=[...labels,...fLabels];
  const hFull=[...sales, fVals[0], ...new Array(fVals.length-1).fill(null)];
  const fFull=[...new Array(n-1).fill(null), sales[n-1], ...fVals];
  const upperFull=[...new Array(n).fill(null), ...fUpper];
  const lowerFull=[...new Array(n).fill(null), ...fLower];
  const aPts=new Array(allLabels.length).fill(null);
  DATA.anomalies.forEach(a=>{const i=labels.indexOf(a.Month);if(i!==-1)aPts[i]=sales[i]});

  new Chart(ctx,{
    type:"line",
    data:{labels:allLabels,datasets:[
      {label:"Confidence Band",data:upperFull,borderColor:"transparent",
       backgroundColor:"rgba(196,160,82,0.08)",fill:"+1",tension:.35,pointRadius:0,order:4},
      {label:"_lower",data:lowerFull,borderColor:"transparent",
       backgroundColor:"transparent",fill:false,tension:.35,pointRadius:0,order:5},
      {label:"Historical",data:hFull,borderColor:"#7eb8ff",borderWidth:2.5,
       backgroundColor:mkGrad(ctx,"#7eb8ff"),fill:true,tension:.35,pointRadius:0,pointHoverRadius:5,order:2},
      {label:"Forecast (Prophet)",data:fFull,borderColor:"#c4a052",borderWidth:2.5,
       borderDash:[6,5],backgroundColor:mkGrad(ctx,"#c4a052",.1),fill:true,tension:.35,
       pointRadius:0,pointHoverRadius:5,order:3},
      {label:"Anomaly",data:aPts,pointRadius:7,pointHoverRadius:9,
       pointBackgroundColor:"#4dd6a3",pointBorderColor:"#090d1a",pointBorderWidth:2,
       showLine:false,order:1}
    ]},
    options:{responsive:true,maintainAspectRatio:false,animation:{duration:900},
      plugins:{
        legend:{display:false},
        tooltip:{...gTT,
          filter:item=>item.dataset.label!=='_lower'&&item.dataset.label!=='Confidence Band',
          callbacks:{label:c=>{
            if(c.dataset.label==='_lower'||c.dataset.label==='Confidence Band') return null;
            return c.parsed.y!=null?" "+fmt(c.parsed.y):null;
          }}}},
      scales:{
        x:{grid:gGrid,ticks:{...gTick,maxTicksLimit:12}},
        y:{grid:gGrid,ticks:{...gTick,callback:v=>"$"+fmtK(v)}}},
      elements:{point:{radius:0,hoverRadius:4}}}
  });
})();"""


# ── 5. Patch files ────────────────────────────────────────────────────────────
def patch_file(label, path_str, patch_fn):
    p = Path(path_str)
    if not p.exists():
        print(f"    ⚠  {label} not found at {path_str} — skipping")
        return
    html = p.read_text(encoding="utf-8")
    html, notes = patch_fn(html)
    p.write_text(html, encoding="utf-8")
    print(f"    ✓  {label} → {p.resolve()}")
    for note in notes:
        print(f"       {note}")


# ── dashboard.html patches ────────────────────────────────────────────────────
def patch_dashboard(html):
    notes = []

    # Inject PROPHET constants after ND2 block
    nd2_pat = re.compile(r'(const ND2\s*=\s*\{.*?\};)', re.DOTALL)
    if nd2_pat.search(html):
        # Remove any previously injected block first
        html = re.sub(
            r'\n\nconst PROPHET_SALES.*?FORECAST_MODEL = "[^"]+";',
            '', html, flags=re.DOTALL
        )
        html = nd2_pat.sub(r'\1\n\n' + forecast_js_block, html, count=1)
        notes.append("Prophet constants injected after ND2")
    else:
        notes.append("⚠  ND2 block not found — constants not injected")

    # Replace hero chart block
    hero_pat = re.compile(
        r'/\* 1\. Hero.*?(?:Sales \+ Forecast|Sales \+ Prophet Forecast).*?\}\)\(\);',
        re.DOTALL
    )
    if hero_pat.search(html):
        html = hero_pat.sub(new_hero_chart, html, count=1)
        notes.append("Hero chart replaced with Prophet version")
    else:
        notes.append("⚠  Hero chart block not found — chart uses linear fallback")

    # Update legend label
    html = html.replace(
        '<span class="lpdash"></span>Forecast</span>',
        '<span class="lpdash"></span>Forecast (Prophet)</span>'
    )

    return html, notes


# ── report.html patches ───────────────────────────────────────────────────────
def patch_report(html):
    notes = []

    # Replace stub block with real values (handles both first-run and re-run)
    if report_stub_block in html:
        html = html.replace(report_stub_block, report_filled_block, 1)
        notes.append("Prophet stubs replaced with forecast data")
    else:
        # Already been patched — update values in-place
        already_pat = re.compile(
            r'var PROPHET_SALES\s*=\s*\[.*?\];\s*\n'
            r'var PROPHET_PROFIT\s*=\s*\[.*?\];\s*\n'
            r'var FORECAST_MODEL\s*=\s*"[^"]*";',
            re.DOTALL
        )
        if already_pat.search(html):
            html = already_pat.sub(report_filled_block, html, count=1)
            notes.append("Existing Prophet data updated with fresh forecast")
        else:
            notes.append("⚠  Prophet stub block not found — report.html may need manual check")

    return html, notes


print("[5/5] Patching HTML files …")
patch_file("dashboard.html", args.dashboard, patch_dashboard)
patch_file("report.html",    args.report,    patch_report)


# ── Summary ───────────────────────────────────────────────────────────────────
print(f"\n✅  Done!  Prophet forecast ({args.periods} months) baked into both files.\n")
print(f"  {'Month':<10}  {'Sales (yhat)':>14}  {'80% CI':>22}  {'Profit (yhat)':>14}")
print(f"  {'-'*10}  {'-'*14}  {'-'*22}  {'-'*14}")
for s, p in zip(sales_fc, profit_fc):
    ci = f"[${s['yhat_lower']:>8,.0f} – ${s['yhat_upper']:>8,.0f}]"
    print(f"  {s['ds']:<10}  ${s['yhat']:>13,.0f}  {ci}  ${p['yhat']:>13,.0f}")