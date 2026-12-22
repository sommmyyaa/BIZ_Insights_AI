import os
import re
import time
import warnings
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

# Keeps chart helpers inside the agents from opening pop-up windows (plt.show()).
os.environ.setdefault("MPLBACKEND", "Agg")

import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="BizInsight AI", page_icon="📈", layout="wide")

NAVY, CYAN, GAIN, LOSS = "#002E6E", "#00B9F5", "#16A34A", "#DC2626"


def _flat(html: str) -> str:
    """HTML on one line. Markdown turns indented / blank-line HTML into a code block."""
    return " ".join(line.strip() for line in html.splitlines() if line.strip())


LOGO_SVG = _flat("""
<svg class="bz-logo" width="{s}" height="{s}" viewBox="0 0 120 120" fill="none">
  <rect width="120" height="120" rx="30" fill="#00B9F5"/>
  <path class="bz-line" d="M24 80 L48 54 L66 70 L96 34" stroke="#002E6E" stroke-width="9"
        stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="96" cy="34" r="7" fill="#002E6E"/>
</svg>
""")

# Light, friendly start-up screen (logo, wordmark, loading bar), like opening a payments app.
# Timings are shorter than before (fades out at 1.8s) and the page no longer blocks on them.
INTRO_HTML = _flat("""
<style>
.bz-intro{position:fixed;inset:0;z-index:999999;
  background:linear-gradient(180deg,#FFFFFF 0%,#E6F6FE 100%);
  display:flex;flex-direction:column;align-items:center;justify-content:center;
  animation:bzFade .5s ease 1.8s forwards}
.bz-intro .bz-logo{animation:bzPop .8s cubic-bezier(.2,1.4,.4,1) both;
  filter:drop-shadow(0 10px 24px rgba(0,185,245,.35))}
.bz-intro .bz-line{stroke-dasharray:90;stroke-dashoffset:90;animation:bzDraw .7s ease .3s forwards}
.bz-name{font:700 42px/1 "Segoe UI",system-ui,sans-serif;color:#002E6E;margin-top:22px;
  animation:bzText .7s ease .5s both}
.bz-name span{color:#00B9F5}
.bz-welcome{font:500 18px/1.4 "Segoe UI",system-ui,sans-serif;color:#2B5C93;margin-top:12px;
  animation:bzText .7s ease .8s both}
.bz-bar{width:150px;height:4px;border-radius:4px;background:#CDEAF8;margin-top:34px;overflow:hidden;
  animation:bzText .5s ease 1s both}
.bz-bar i{display:block;height:100%;width:0;background:linear-gradient(90deg,#002E6E,#00B9F5);
  animation:bzLoad .8s ease 1s forwards}
@keyframes bzPop{from{transform:scale(.4);opacity:0}to{transform:scale(1);opacity:1}}
@keyframes bzDraw{to{stroke-dashoffset:0}}
@keyframes bzText{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
@keyframes bzLoad{to{width:100%}}
@keyframes bzFade{to{opacity:0;visibility:hidden}}
@media (prefers-reduced-motion:reduce){.bz-intro,.bz-intro *{animation-duration:.01s!important;animation-delay:0s!important}}
</style>
<div class="bz-intro">__LOGO__
  <div class="bz-name">BizInsight <span>AI</span></div>
  <div class="bz-welcome">Welcome! Getting your analyst ready...</div>
  <div class="bz-bar"><i></i></div>
</div>
""".replace("__LOGO__", LOGO_SVG.format(s=112)))

THEME_CSS = _flat("""
<style>
.bz-hero{background:linear-gradient(120deg,#002E6E,#00629F 65%,#00B9F5);color:#fff;
  padding:24px 28px;border-radius:18px;margin-bottom:14px;display:flex;align-items:center;gap:18px}
.bz-hero h1{margin:0;font-size:30px;line-height:1.2;color:#fff;padding:0;letter-spacing:-.01em}
.bz-hero p{margin:6px 0 0;color:rgba(255,255,255,.88);font-size:16px}
.bz-hero .bz-line{stroke-dasharray:none;stroke-dashoffset:0}
.bz-steps{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:0 0 14px}
.bz-step{display:flex;gap:12px;align-items:center;border:1px solid rgba(0,185,245,.35);
  border-radius:14px;padding:12px 14px;opacity:.6}
.bz-step.on{opacity:1;border-color:#00B9F5;background:rgba(0,185,245,.12)}
.bz-step.done{opacity:1;border-color:#16A34A}
.bz-step b{display:block}
.bz-step small{display:block;opacity:.75}
.bz-num{flex:none;width:30px;height:30px;border-radius:50%;display:grid;place-items:center;
  background:rgba(0,185,245,.25);font-weight:700}
.bz-step.on .bz-num{background:#00B9F5;color:#002E6E}
.bz-step.done .bz-num{background:#16A34A;color:#fff}
.bz-agents{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:10px}
.bz-chip{border:1px solid rgba(0,185,245,.45);border-radius:999px;padding:6px 14px;font-size:14px}
.bz-chip small{opacity:.75;margin-left:8px}
.bz-chip.idle{background:rgba(0,185,245,.10)}
.bz-chip.waiting{opacity:.6}
.bz-chip.run{border-color:#F2A54F;background:rgba(242,165,79,.18);font-weight:600}
.bz-chip.done{border-color:#16A34A;background:rgba(22,163,74,.16);font-weight:600}
.bz-chip.skip{opacity:.45;border-style:dashed}
.bz-chip.error{border-color:#DC2626;background:rgba(220,38,38,.16)}
.bz-badge{display:inline-block;border-radius:999px;padding:5px 14px;font-weight:600;font-size:15px;margin-bottom:8px}
.bz-badge.up{background:rgba(22,163,74,.16);color:#16A34A}
.bz-badge.down{background:rgba(220,38,38,.16);color:#DC2626}
.stButton>button{border-radius:999px;background:#002E6E;color:#fff;border:0;
  padding:.5rem 1.5rem;font-weight:600}
.stButton>button:hover{background:#00B9F5;color:#002E6E}
[data-testid="stMetric"]{background:rgba(0,185,245,.08);border:1px solid rgba(0,185,245,.35);
  border-radius:14px;padding:14px 16px}
.stTabs [aria-selected="true"]{color:#00B9F5}
.stTextInput input{border-radius:999px}
@media (max-width:640px){.bz-steps{grid-template-columns:1fr}.bz-hero{flex-direction:column;align-items:flex-start}}
</style>
""")


def show_intro():
    """Start-up logo screen. Runs once per browser session.

    No time.sleep() and no st.rerun(): the overlay animates and fades out by itself
    (pure CSS) while the backend imports below load, so the animation costs no extra time.
    """
    if st.session_state.get("intro_done"):
        return
    st.markdown(INTRO_HTML, unsafe_allow_html=True)
    st.session_state.intro_done = True


show_intro()

# Backend imports come after the intro so the logo appears instantly.
from tools.retail_data_pipeline import (  # noqa: E402
    process_sales_file,
    process_inventory_file,
    process_orders_file,
)
from config.standard_schema import (  # noqa: E402
    SALES_SCHEMA,
    INVENTORY_SCHEMA,
    ORDERS_SCHEMA,
)
from agents.sql_agent import run_sql_agent  # noqa: E402
from agents.visualization_agent import run_visualization_agent  # noqa: E402

# =====================================================================
# AGENT CONNECTION LAYER
#   SQL Agent            run_sql_agent(question)            [connected]
#   Visualization Agent  run_visualization_agent(question)  [connected, runs after every SQL run]
#   Orchestrator         agents/orchestrator.py -> plan_question(question)
#                        returns {"status", "plan": ["sql", "visualization", ...], "reason"}
#                        PLANNING ONLY. It must NOT run any agent. (run_orchestrator runs
#                        a whole agent, so calling it here would do the SQL work twice.)
#   Predictive Agent     agents/predictive_agent.py -> run_predictive_agent(df, question)
#                        returns {"status", "summary", "forecast": DataFrame}
#   ML Agent             agents/ml_agent.py -> run_ml_agent(horizon=7)
#                        Loads the registered Sales table from DuckDB itself, compares a baseline
#                        and a Random Forest by MAE, and forecasts total daily units.
#                        returns {"status", "selected_model", "baseline_mae",
#                                 "random_forest_mae", "forecast": [{"date", "predicted_units"}]}
#                        It needs only the question's horizon, so it runs IN PARALLEL with SQL.
# If the planner / predictive / ML files do not exist yet, small built-in versions run.
# =====================================================================
import importlib  # noqa: E402


def load_agent(module: str, func: str):
    try:
        return getattr(importlib.import_module(module), func)
    except Exception:
        return None


ORCH = load_agent("agents.orchestrator", "plan_question")
PRED = load_agent("agents.predictive_agent", "run_predictive_agent")
ML = load_agent("agents.ml_agent", "run_ml_agent")

AGENTS = [
    ("orchestrator", "Orchestrator", ORCH),
    ("sql", "SQL Agent", run_sql_agent),
    ("visualization", "Visualization Agent", run_visualization_agent),
    ("predictive", "Predictive Agent", PRED),
    ("ml", "ML Agent", ML),
]


def pipeline_html(states: dict) -> str:
    labels = {"waiting": "Waiting", "run": "Running...", "done": "Done",
              "skip": "Not needed", "error": "Failed"}
    chips = ""
    for key, name, fn in AGENTS:
        s = states.get(key, "idle")
        text = ("Connected" if fn else "Built-in") if s == "idle" else labels[s]
        chips += f'<span class="bz-chip {s}">{name}<small>{text}</small></span>'
    return _flat(f'<div class="bz-agents">{chips}</div>')


def stepper_html(step: int) -> str:
    items = [("Add data", "Upload your CSV files"),
             ("Register", "Load them into DuckDB"),
             ("Ask", "Get answers and charts")]
    html = ""
    for i, (title, desc) in enumerate(items, 1):
        cls = "done" if i < step else "on" if i == step else ""
        mark = "✓" if i < step else str(i)
        html += (f'<div class="bz-step {cls}"><span class="bz-num">{mark}</span>'
                 f'<div><b>{title}</b><small>{desc}</small></div></div>')
    return _flat(f'<div class="bz-steps">{html}</div>')


# ------------------------------------------------------------- charts
def trend_series(df: pd.DataFrame):
    """Return (series, is_time, metric) from the first numeric column, or None."""
    df = df.copy()
    for c in df.columns:  # DuckDB can return Decimal columns; treat them as numbers
        if df[c].dtype == object:
            conv = pd.to_numeric(df[c], errors="coerce")
            if conv.notna().all():
                df[c] = conv
    nums = df.select_dtypes("number").columns.tolist()
    if not nums or len(df) < 2:
        return None
    metric = nums[0]
    labels = [c for c in df.columns if c not in nums]
    if not labels:
        return df[metric].reset_index(drop=True), False, metric
    label = labels[0]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        times = pd.to_datetime(df[label], errors="coerce")
    if times.notna().mean() > 0.8:
        d = df.assign(_t=times).sort_values("_t")
        return d.set_index(label)[metric], True, metric
    return df.set_index(label)[metric], False, metric


def draw_viz(v: dict):
    """Draw the chart chosen by the Visualization Agent. Green = profit / growth, red = loss / decline."""
    df = pd.DataFrame(v.get("data") or [])
    x, y, kind = v.get("x_column"), v.get("y_column"), v.get("chart_type")
    if df.empty or x not in df or y not in df:
        st.info("The Visualization Agent returned no data to draw.")
        return
    xt, yt = x.replace("_", " ").title(), y.replace("_", " ").title()
    vals = pd.to_numeric(df[y], errors="coerce").fillna(0)
    df[y] = vals

    is_time = False
    looks_time = pd.api.types.is_datetime64_any_dtype(df[x]) or (
        not pd.api.types.is_numeric_dtype(df[x])
        and any(w in x.lower() for w in ("date", "month", "year", "day", "week"))
    )
    if looks_time:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            t = pd.to_datetime(df[x], errors="coerce")
        if t.notna().all():
            df[x], is_time = t, True
            df = df.sort_values(x).reset_index(drop=True)
            vals = df[y]

    if is_time and len(df) > 1:
        up = vals.iloc[-1] >= vals.iloc[0]
        pct = (vals.iloc[-1] - vals.iloc[0]) / abs(vals.iloc[0]) * 100 if vals.iloc[0] else 0.0
        df["_color"] = [GAIN if c >= 0 else LOSS for c in vals.diff().fillna(0)]
        badge = f"{'▲ Profit trend: growing' if up else '▼ Loss trend: declining'} ({pct:+.1f}%)"
    else:
        up = vals.sum() >= 0
        df["_color"] = [GAIN if c >= 0 else LOSS for c in vals]
        badge = f"{'▲ Profitable' if up else '▼ Loss-making'}: total {vals.sum():,.0f}"
    main = GAIN if up else LOSS
    st.markdown(f'<span class="bz-badge {"up" if up else "down"}">{badge}</span>',
                unsafe_allow_html=True)

    if kind == "pie" and is_time:
        df[x], is_time = df[x].dt.strftime("%Y-%m-%d"), False
    xtype = "T" if is_time else "N"
    tips = [alt.Tooltip(f"{x}:{xtype}", title=xt), alt.Tooltip(f"{y}:Q", title=yt, format=",.0f")]
    xenc = alt.X(f"{x}:{xtype}", title=xt, sort=None if is_time else "-y")
    yenc = alt.Y(f"{y}:Q", title=yt)
    color = alt.Color("_color:N", scale=None, legend=None)

    if kind == "pie":
        chart = alt.Chart(df).mark_arc(innerRadius=60).encode(
            theta=alt.Theta(f"{y}:Q"),
            color=alt.Color(f"{x}:N", scale=alt.Scale(scheme="greens" if up else "reds"), title=xt),
            tooltip=tips)
    elif kind == "line":
        base = alt.Chart(df).encode(x=xenc, y=yenc, tooltip=tips)
        chart = base.mark_line(color=main, strokeWidth=3) + \
            base.mark_point(size=80, filled=True).encode(color=color)
    else:
        chart = alt.Chart(df).mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6).encode(
            x=xenc, y=yenc, color=color, tooltip=tips)
    st.altair_chart(chart.properties(height=380), use_container_width=True)
    st.caption(f"{yt} by {xt} · {kind} chart · green = profit or growth, red = loss or decline")


# -------------------------------------------------- built-in fallbacks
ML_WORDS = ("cluster", "segment", "anomal", "outlier", "classif", "churn", "regression",
            "correlat", "train", "model", "feature importance", "risk score", "unusual",
            "forecast", "predict", "projection", "future", "next week", "next month")


def horizon_from_question(question: str, default: int = 7) -> int:
    """'next 14 days' -> 14, 'next 2 weeks' -> 14, 'next month' -> 30. Capped at 90 days."""
    t = question.lower()
    m = re.search(r"(\d+)\s*(day|week|month)", t)
    if m:
        days = int(m.group(1)) * {"day": 1, "week": 7, "month": 30}[m.group(2)]
    elif "next month" in t:
        days = 30
    elif "next week" in t:
        days = 7
    else:
        days = default
    return max(1, min(days, 90))


def normalize_ml_result(res) -> dict:
    """Turn the ML agent's raw result into the shape render_ml() draws."""
    if not isinstance(res, dict):
        return {"status": "error", "summary": "ML agent returned an unexpected result."}
    if res.get("status") != "success":
        reason = res.get("message") or res.get("answer") or "unknown error"
        return {"status": res.get("status", "error"), "summary": f"ML agent error: {reason}"}
    if not isinstance(res.get("forecast"), list):
        return res  # already in the generic shape (summary / metrics / data / figure)

    fc = pd.DataFrame(res["forecast"])
    if fc.empty:
        return {"status": "skipped", "summary": "The ML agent returned an empty forecast."}
    fc["date"] = pd.to_datetime(fc["date"], errors="coerce")
    fc = fc.rename(columns={"date": "Date", "predicted_units": "Predicted Units"})
    model = res.get("selected_model", "model")
    days = len(fc)
    return {
        "status": "success",
        "summary": (f"**{model}** had the lower error, so it was used to forecast total daily "
                    f"sales units for the next **{days} days**."),
        "metrics": {"Selected model": model,
                    "Baseline MAE": res.get("baseline_mae"),
                    "Random Forest MAE": res.get("random_forest_mae"),
                    "Forecast days": days},
        "data": fc.assign(Date=fc["Date"].dt.strftime("%Y-%m-%d")),
        "chart_df": fc,
    }


def builtin_orchestrator(question: str) -> dict:
    """Instant keyword planner. SQL and Visualization always run; Predictive / ML only on request."""
    t = question.lower()
    plan = ["sql", "visualization"]
    forecast_words = ("forecast", "predict", "prediction", "future sales",
                      "demand prediction", "projection", "next week", "next month")
    if any(w in t for w in forecast_words):
        plan.append("ml")
    elif any(w in t for w in ML_WORDS):
        plan.append("ml")
    elif any(w in t for w in ("trend extrapolation", "linear trend forecast")):
        plan.append("predictive")
    return {"status": "success", "plan": plan, "reason": "Built-in keyword router"}


def builtin_predictive(df: pd.DataFrame, question: str) -> dict:
    ts = trend_series(df)
    if ts is None or not ts[1]:
        return {"status": "skipped",
                "summary": "A forecast needs a numeric value over time (for example revenue by date)."}
    series, _, metric = ts
    k = min(6, len(series))
    tail = series.iloc[-k:]
    slope = (tail.iloc[-1] - tail.iloc[0]) / max(k - 1, 1)
    last = series.iloc[-1]
    fc = pd.DataFrame({"Period": ["+1", "+2", "+3"],
                       metric: [round(last + slope * i, 2) for i in (1, 2, 3)]})
    return {"status": "success", "forecast": fc,
            "summary": "Built-in straight-line trend over the last periods. Replace with your Predictive agent."}


def builtin_ml(df: pd.DataFrame, question: str) -> dict:
    """Light pandas-only ML fallback: flags statistical outliers (z-score > 2) and,
    when the question mentions correlation, shows the correlation matrix."""
    df = df.copy()
    for c in df.columns:
        if df[c].dtype == object:
            conv = pd.to_numeric(df[c], errors="coerce")
            if conv.notna().all():
                df[c] = conv
    nums = df.select_dtypes("number").columns.tolist()
    if not nums or len(df) < 5:
        return {"status": "skipped",
                "summary": "The ML step needs at least 5 rows with a numeric column."}
    metric = nums[0]
    s = df[metric]
    std = s.std()
    if not std or pd.isna(std):
        return {"status": "skipped", "summary": f"'{metric}' has no variation to analyse."}

    if "correlat" in question.lower() and len(nums) >= 2:
        corr = df[nums].corr().round(3).reset_index().rename(columns={"index": "Column"})
        return {"status": "success",
                "summary": "Correlation between the numeric columns (1 = move together, -1 = move opposite).",
                "metrics": {"Numeric columns": len(nums), "Rows": len(df)},
                "data": corr}

    z = (s - s.mean()) / std
    flagged = df.assign(z_score=z.round(2))[z.abs() > 2].sort_values("z_score", key=abs, ascending=False)
    return {"status": "success",
            "summary": (f"Built-in outlier check on '{metric}': {len(flagged)} of {len(df)} rows are "
                        "more than 2 standard deviations from the mean. "
                        "Add agents/ml_agent.py to use your own ML agent."),
            "metrics": {"Rows": len(df), "Outliers": len(flagged),
                        "Mean": float(s.mean()), "Std dev": float(std)},
            "data": flagged.head(50) if len(flagged) else None}


def chart_spec_from_df(df: pd.DataFrame):
    """Chart spec (same shape as the Visualization Agent's result) built from the SQL table."""
    df = df.copy()
    for c in df.columns:
        if df[c].dtype == object:
            conv = pd.to_numeric(df[c], errors="coerce")
            if conv.notna().all():
                df[c] = conv
    nums = df.select_dtypes("number").columns.tolist()
    labels = [c for c in df.columns if c not in nums]
    if not nums or not labels or len(df) < 2:
        return None
    x, y = labels[0], nums[0]
    timey = pd.api.types.is_datetime64_any_dtype(df[x]) or any(
        w in x.lower() for w in ("date", "month", "year", "day", "week"))
    return {"x_column": x, "y_column": y, "chart_type": "line" if timey else "bar",
            "data": df[[x, y]].head(200).to_dict("records")}


# --------------------------------------------------------- the pipeline
def _safe_call(fn, *args):
    """Run an agent and turn any exception into an error result (safe inside a thread)."""
    try:
        return fn(*args)
    except Exception as e:
        return {"status": "error", "answer": f"Agent error: {e}"}


def run_pipeline(question: str, pipe_ph) -> dict:
    states = {k: "waiting" for k, _, _ in AGENTS}
    out = {"notes": [], "agents": [], "question": question}
    t0 = time.time()

    def push(key, state):
        states[key] = state
        pipe_ph.markdown(pipeline_html(states), unsafe_allow_html=True)

    # 1. Planner (instant keyword routing, no LLM call, no agent is executed here).
    push("orchestrator", "run")
    try:
        plan_res = (ORCH or builtin_orchestrator)(question)
    except Exception as e:
        plan_res = builtin_orchestrator(question)
        out["notes"].append(f"Planner error ({e}); used the built-in router.")
    plan = list(plan_res.get("plan") or ["sql"])
    for must in ("sql", "visualization"):
        if must not in plan:
            plan.append(must)
    order = ["sql", "visualization", "predictive", "ml"]
    plan.sort(key=lambda k: order.index(k) if k in order else 9)
    out["plan"], out["reason"] = plan, plan_res.get("reason", "")
    out["agents"].append("Orchestrator")
    push("orchestrator", "done")
    for optional in ("predictive", "ml"):
        if optional not in plan:
            states[optional] = "skip"

    # 2 + 3. SQL and Visualization agents run IN PARALLEL.
    # Both only need the question, so the total wait is max(SQL, Viz) instead of SQL + Viz.
    # Only the main thread touches Streamlit (push); the worker threads just call the agents.
    # The connected ML agent reads the Sales table from DuckDB itself, so it joins them in parallel.
    ml_parallel = ("ml" in plan and ML is not None
                   and "sales" in st.session_state.get("registered_tables", []))
    push("sql", "run")
    push("visualization", "run")
    if ml_parallel:
        push("ml", "run")
    ml_raw = None
    with ThreadPoolExecutor(max_workers=3) as pool:
        f_sql = pool.submit(_safe_call, run_sql_agent, question)
        f_viz = pool.submit(_safe_call, run_visualization_agent, question)
        f_ml = pool.submit(_safe_call, ML, horizon_from_question(question)) if ml_parallel else None
        sql_res = f_sql.result()
        viz_res = f_viz.result()
        if f_ml is not None:
            ml_raw = f_ml.result()

    out["sql"], out["visualization"] = sql_res, viz_res
    out["agents"] += ["SQL", "Visualization"]
    push("sql", "done" if sql_res.get("status") == "success" else "error")
    viz_ok = viz_res.get("status") == "success"
    push("visualization", "done" if viz_ok else "error")
    if ml_parallel:
        out["ml"] = normalize_ml_result(ml_raw)
        out["agents"].append("ML")
        ml_status = out["ml"].get("status")
        push("ml", "done" if ml_status == "success" else ("skip" if ml_status == "skipped" else "error"))

    data = sql_res.get("data")
    out["data"] = data if isinstance(data, pd.DataFrame) and not data.empty else None
    viz_df = pd.DataFrame(viz_res["data"]) if viz_ok and viz_res.get("data") else None
    if not viz_ok and out["data"] is not None:
        out["fallback_viz"] = chart_spec_from_df(out["data"])

    # Table the downstream agents (Predictive, ML) work from.
    src = out["data"] if out["data"] is not None else viz_df

    # 4. Predictive agent (only when the question asks for a forecast)
    if "predictive" in plan:
        if src is None:
            out["predictive"] = {"status": "skipped", "summary": "No table available to forecast from."}
            push("predictive", "skip")
        else:
            push("predictive", "run")
            try:
                out["predictive"] = (PRED or builtin_predictive)(src, question)
            except Exception as e:
                out["predictive"] = {"status": "error", "summary": f"Predictive agent error: {e}"}
            out["agents"].append("Predictive")
            ok = out["predictive"].get("status") == "success"
            push("predictive", "done" if ok else ("skip" if out["predictive"].get("status") == "skipped" else "error"))
        out["forecast_src"] = src

    # 5. ML agent when it could not run in parallel (not connected, or no Sales table registered)
    if "ml" in plan and not ml_parallel:
        if ML is not None:
            out["ml"] = {"status": "skipped",
                         "summary": "The ML forecasting agent needs the Sales table. "
                                    "Upload and register Sales data first."}
            push("ml", "skip")
        elif src is None:
            out["ml"] = {"status": "skipped", "summary": "No table available for the ML agent."}
            push("ml", "skip")
        else:
            push("ml", "run")
            try:
                out["ml"] = builtin_ml(src, question)
            except Exception as e:
                out["ml"] = {"status": "error", "summary": f"ML agent error: {e}"}
            out["agents"].append("ML")
            ml_status = out["ml"].get("status")
            push("ml", "done" if ml_status == "success" else ("skip" if ml_status == "skipped" else "error"))

    out["states"] = states
    out["seconds"] = round(time.time() - t0, 1)
    return out


def render_ml(m: dict):
    """Show the ML agent's summary, metrics, forecast chart, table and figure (all optional)."""
    st.markdown(m.get("summary", ""))

    metrics = m.get("metrics")
    if isinstance(metrics, dict) and metrics:
        items = [(k, v) for k, v in metrics.items() if v is not None][:4]
        for col, (k, v) in zip(st.columns(len(items)), items):
            col.metric(str(k), f"{v:,.2f}" if isinstance(v, float)
                       else f"{v:,}" if isinstance(v, int) else str(v))

    chart_df = m.get("chart_df")
    if isinstance(chart_df, pd.DataFrame) and not chart_df.empty:
        chart = alt.Chart(chart_df).mark_line(color=CYAN, strokeWidth=3, point=True).encode(
            x=alt.X("Date:T", title="Date"),
            y=alt.Y("Predicted Units:Q", title="Predicted Units"),
            tooltip=[alt.Tooltip("Date:T"), alt.Tooltip("Predicted Units:Q", format=",.1f")])
        st.altair_chart(chart.properties(height=320), use_container_width=True)

    table = m.get("data")
    if isinstance(table, pd.DataFrame) and not table.empty:
        st.dataframe(table, use_container_width=True, hide_index=True)

    fig = m.get("figure")
    if fig is not None:
        if hasattr(fig, "savefig"):          # matplotlib Figure
            st.pyplot(fig)
        elif isinstance(fig, (alt.Chart, alt.LayerChart, alt.VConcatChart, alt.HConcatChart)):
            st.altair_chart(fig, use_container_width=True)
        else:
            try:
                st.plotly_chart(fig, use_container_width=True)
            except Exception:
                st.write(fig)


def render_result(out: dict):
    for note in out["notes"]:
        st.warning(note)
    sql_res, viz_res = out["sql"], out["visualization"]
    sql_ok = sql_res.get("status") == "success"
    viz_ok = viz_res.get("status") == "success"
    question_text = out.get("question", "").lower()
    is_forecast_question = any(
        word in question_text
        for word in ("forecast", "predict", "prediction", "future sales",
                     "demand prediction", "projection", "next week", "next month")
    )
    ml_result = out.get("ml", {})
    ml_forecast_ok = is_forecast_question and ml_result.get("status") == "success"

    st.subheader("Your answer")
    if out.get("cached"):
        st.success("Instant answer (same question as before on the same data). "
                   f"Agents used: {' → '.join(out['agents'])}")
    else:
        st.success(f"Done in {out['seconds']}s. Agents used: {' → '.join(out['agents'])}")

    if ml_forecast_ok:
        with st.container(border=True):
            st.markdown("### Sales demand forecast")
            st.markdown(ml_result.get("summary", ""))
            metrics = ml_result.get("metrics", {})
            metric_cols = st.columns(4)
            for col, (label, value) in zip(metric_cols, metrics.items()):
                if value is not None:
                    col.metric(label, f"{value:,.2f}" if isinstance(value, (int, float)) else str(value))
            forecast_df = ml_result.get("chart_df")
            if isinstance(forecast_df, pd.DataFrame) and not forecast_df.empty:
                forecast_chart = alt.Chart(forecast_df).mark_line(
                    color=CYAN, strokeWidth=3, point=True
                ).encode(
                    x=alt.X("Date:T", title="Forecast date"),
                    y=alt.Y("Predicted Units:Q", title="Predicted units"),
                    tooltip=[
                        alt.Tooltip("Date:T", title="Date"),
                        alt.Tooltip("Predicted Units:Q", format=",.2f"),
                    ],
                )
                st.altair_chart(forecast_chart.properties(height=320), use_container_width=True)
            forecast_table = ml_result.get("data")
            if isinstance(forecast_table, pd.DataFrame) and not forecast_table.empty:
                st.dataframe(forecast_table, use_container_width=True, hide_index=True)
            st.caption(
                "These are model predictions of units sold, not recorded historical sales "
                "or revenue values."
            )
    elif sql_ok:
        with st.container(border=True):
            st.markdown(sql_res["answer"])
    else:
        st.error(sql_res.get("answer", "The SQL agent failed."))

    if viz_ok:
        with st.container(border=True):
            st.markdown("**Chart**")
            draw_viz(viz_res)
    elif out.get("fallback_viz"):
        st.info(f"The Visualization Agent could not chart this ({viz_res.get('answer', 'unknown reason')}). "
                "Showing a chart from the SQL result instead.")
        with st.container(border=True):
            st.markdown("**Chart**")
            draw_viz(out["fallback_viz"])
    else:
        st.warning(f"Visualization Agent: {viz_res.get('answer', 'could not create a chart.')}")

    names = []
    if sql_ok:
        names.append("SQL")
    if out.get("data") is not None:
        names.append("Data")
    if out.get("predictive", {}).get("status") == "success":
        names.append("Forecast")
    if out.get("ml", {}).get("status") == "success":
        names.append("ML")
    if names:
        tabs = dict(zip(names, st.tabs(names)))
        if "SQL" in tabs:
            with tabs["SQL"]:
                st.code(sql_res["sql"], language="sql")
        if "Data" in tabs:
            with tabs["Data"]:
                st.dataframe(out["data"], use_container_width=True, hide_index=True)
        if "Forecast" in tabs:
            with tabs["Forecast"]:
                p = out["predictive"]
                st.markdown(p.get("summary", ""))
                fc = p.get("forecast")
                if isinstance(fc, pd.DataFrame):
                    st.dataframe(fc, use_container_width=True, hide_index=True)
                    ts = trend_series(out["forecast_src"])
                    if ts is not None and fc.shape[1] >= 2:
                        series = ts[0]
                        vals = pd.concat([
                            series.rename("value").set_axis(series.index.astype(str)),
                            pd.Series(fc.iloc[:, 1].values, index=fc.iloc[:, 0].astype(str), name="value"),
                        ])
                        st.line_chart(vals, color=GAIN if vals.iloc[-1] >= vals.iloc[0] else LOSS)
        if "ML" in tabs:
            with tabs["ML"]:
                render_ml(out["ml"])

    # Skipped / failed notices for the optional agents
    if out.get("predictive", {}).get("status") == "skipped":
        st.caption(out["predictive"]["summary"])
    if out.get("ml", {}).get("status") == "skipped":
        st.caption(out["ml"]["summary"])
    if out.get("ml", {}).get("status") == "error":
        st.warning(out["ml"]["summary"])


# ------------------------------------------------------------------ header
hour = datetime.now().hour
greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 17 else "Good evening"

st.markdown(THEME_CSS, unsafe_allow_html=True)
st.markdown(
    _flat(f"""
    <div class="bz-hero">{LOGO_SVG.format(s=64)}
      <div><h1>{greeting}! Welcome to BizInsight AI 👋</h1>
      <p>Your AI business analyst. Add your data, ask in plain English, and get answers with charts.</p></div>
    </div>
    """),
    unsafe_allow_html=True,
)
step_ph = st.empty()
pipe_ph = st.empty()
pipe_ph.markdown(pipeline_html(st.session_state.get("last_states", {})), unsafe_allow_html=True)
kpi_ph = st.empty()  # filled at the end of the script, so it is never one step behind

# ------------------------------------------------ Step 1 and Step 2: add data
st.write(
    "Upload Sales, Inventory, and Orders files independently. "
    "You can upload any one dataset or any combination of datasets."
)


def render_dataset_uploader(
    dataset_key: str,
    dataset_label: str,
    table_name: str,
    processor,
    standard_schema: dict,
):
    """
    Render an independent upload, mapping, confirmation, and registration
    workflow for one dataset. Each dataset keeps its own Streamlit state.
    """

    st.subheader(f"{dataset_label} Data")

    uploaded_file = st.file_uploader(
        f"Upload {dataset_label} file",
        type=["csv", "xlsx", "xls"],
        accept_multiple_files=False,
        key=f"{dataset_key}_file_uploader",
    )

    if not uploaded_file:
        return False

    current_file_signature = (
        uploaded_file.name,
        uploaded_file.size,
    )

    signature_key = f"{dataset_key}_file_signature"
    preview_key = f"{dataset_key}_mapping_result"
    final_key = f"{dataset_key}_pipeline_result"
    manual_key = f"{dataset_key}_manual_mapping"

    # Clear only this dataset's earlier preview if a different file is selected.
    if st.session_state.get(signature_key) != current_file_signature:
        st.session_state[signature_key] = current_file_signature
        st.session_state.pop(preview_key, None)
        st.session_state.pop(final_key, None)
        st.session_state.pop(manual_key, None)

    if st.button(
        f"Preview {dataset_label} Column Mapping",
        key=f"{dataset_key}_preview_button",
    ):
        with st.spinner(f"Loading and analyzing your {dataset_label.lower()} file..."):
            preview_result = processor(uploaded_file)

        st.session_state[preview_key] = preview_result
        st.session_state.pop(final_key, None)
        st.session_state.pop(manual_key, None)

    preview_result = st.session_state.get(preview_key)

    if preview_result:
        preview_status = preview_result.get("status")

        if preview_status in (
            "mapping_confirmation_required",
            "manual_mapping_required",
        ):
            st.success(
                f"File loaded: {preview_result.get('filename', uploaded_file.name)}"
            )

            profile = preview_result.get("profile", {})
            p1, p2, p3 = st.columns(3)
            p1.metric("Rows detected", profile.get("total_rows", "—"))
            p2.metric("Columns detected", profile.get("total_columns", "—"))
            p3.metric("Duplicate rows", profile.get("duplicate_rows", "—"))

            st.markdown(f"**Review the detected {dataset_label.lower()} column mapping**")

            mapping_df = pd.DataFrame(
                [
                    {"Uploaded Column": source, "Standard Column": target}
                    for source, target in preview_result.get("mapping", {}).items()
                ]
            )

            if not mapping_df.empty:
                st.dataframe(
                    mapping_df,
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.info("No columns have been automatically mapped yet.")

            unmatched = preview_result.get("unmatched_columns", [])
            missing_required = preview_result.get("missing_required", [])

            if unmatched:
                st.warning(
                    "The following uploaded columns were not recognized automatically. "
                    "You can map them manually below. Columns left unchanged will remain "
                    "additional columns and will not be used as standard fields."
                )

                already_mapped_targets = set(
                    preview_result.get("mapping", {}).values()
                )
                manual_mapping = {}

                with st.form(f"{dataset_key}_manual_mapping_form"):
                    st.markdown("**Manually map unknown columns**")
                    st.caption(
                        "Choose the matching standard field for each unknown column. "
                        "Select 'Skip this column' if it is not needed."
                    )

                    for source_column in unmatched:
                        available_targets = [
                            standard_column
                            for standard_column in standard_schema.keys()
                            if standard_column not in already_mapped_targets
                        ]

                        selected_target = st.selectbox(
                            f"{source_column} maps to:",
                            options=["— Skip this column —"] + available_targets,
                            key=f"{dataset_key}_manual_{source_column}",
                        )

                        if selected_target != "— Skip this column —":
                            manual_mapping[source_column] = selected_target
                            already_mapped_targets.add(selected_target)

                    apply_manual_mapping_clicked = st.form_submit_button(
                        "Apply Manual Mapping"
                    )

                if apply_manual_mapping_clicked:
                    try:
                        with st.spinner("Applying your manual column mapping..."):
                            updated_preview = processor(
                                uploaded_file,
                                confirm_mapping=False,
                                manual_mapping=manual_mapping,
                            )

                        st.session_state[preview_key] = updated_preview
                        st.session_state[manual_key] = manual_mapping
                        st.session_state.pop(final_key, None)
                        preview_result = updated_preview
                        preview_status = updated_preview.get("status")
                        unmatched = updated_preview.get("unmatched_columns", [])
                        missing_required = updated_preview.get("missing_required", [])

                    except Exception as error:
                        st.error(f"Manual mapping failed: {error}")

            # Refresh the displayed mapping after manual mapping was applied.
            if preview_status in (
                "mapping_confirmation_required",
                "manual_mapping_required",
            ):
                st.markdown("**Final column mapping preview**")

                final_mapping_df = pd.DataFrame(
                    [
                        {"Uploaded Column": source, "Standard Column": target}
                        for source, target in preview_result.get("mapping", {}).items()
                    ]
                )

                if not final_mapping_df.empty:
                    st.dataframe(
                        final_mapping_df,
                        use_container_width=True,
                        hide_index=True,
                    )

                unmatched = preview_result.get("unmatched_columns", [])
                missing_required = preview_result.get("missing_required", [])

                if unmatched:
                    st.info(
                        "Unmapped additional columns: " + ", ".join(unmatched)
                    )

                if missing_required:
                    st.error(
                        "Required standard fields are still missing: "
                        + ", ".join(missing_required)
                    )
                    st.warning(
                        "Map a suitable uploaded column to every required field "
                        "before registering this dataset."
                    )

                if preview_status == "mapping_confirmation_required":
                    st.caption(
                        "Review the final source-to-standard mapping. "
                        "Confirm only when the mapping is appropriate."
                    )

                    if st.button(
                        f"Confirm Mapping & Register {dataset_label} Data",
                        key=f"{dataset_key}_confirm_button",
                    ):
                        manual_mapping = st.session_state.get(manual_key, {})

                        with st.spinner(
                            f"Transforming, validating, and registering "
                            f"{dataset_label.lower()} data..."
                        ):
                            final_result = processor(
                                uploaded_file,
                                confirm_mapping=True,
                                manual_mapping=manual_mapping,
                            )

                        st.session_state[final_key] = final_result

                        if final_result.get("status") == "success":
                            registered_tables = st.session_state.get(
                                "registered_tables", []
                            )
                            if table_name not in registered_tables:
                                registered_tables.append(table_name)

                            st.session_state["registered_tables"] = registered_tables

                            registered_rows_by_table = st.session_state.get(
                                "registered_rows_by_table", {}
                            )
                            registered_rows_by_table[table_name] = (
                                final_result["total_rows"]
                            )
                            st.session_state["registered_rows_by_table"] = (
                                registered_rows_by_table
                            )
                            st.session_state["registered_rows"] = sum(
                                registered_rows_by_table.values()
                            )

                            # New data registered: old answers are no longer valid.
                            st.session_state["data_version"] = (
                                st.session_state.get("data_version", 0) + 1
                            )
                            st.session_state.pop("answer_cache", None)
                            st.session_state.pop("last_out", None)
                            st.session_state.pop("last_states", None)

        elif preview_status == "error":
            st.error(
                f"{preview_result.get('stage', 'Pipeline')}: "
                f"{preview_result.get('message', 'Unable to process this file.')}"
            )

            if preview_result.get("missing_required"):
                st.write(
                    "Missing required columns:",
                    preview_result["missing_required"],
                )

            if preview_result.get("unmatched_columns"):
                st.write(
                    "Unmatched columns:",
                    preview_result["unmatched_columns"],
                )

        else:
            st.error(
                preview_result.get(
                    "message",
                    f"Unexpected {dataset_label.lower()} preview status.",
                )
            )

    final_result = st.session_state.get(final_key)

    if final_result:
        if final_result.get("status") == "success":
            st.success(final_result["message"])
            st.write(f"Registered table: `{table_name}`")
            st.write("Rows:", final_result["total_rows"])
            st.write("Columns:", final_result["total_columns"])
            st.markdown("**Standardized data preview**")
            st.dataframe(
                final_result["data"].head(10),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.error(
                f"{final_result.get('stage', 'Pipeline')}: "
                f"{final_result.get('message', f'{dataset_label} registration failed.')}"
            )

            if final_result.get("missing_required"):
                st.write(
                    "Missing required columns:",
                    final_result["missing_required"],
                )

            if final_result.get("errors"):
                st.write("Errors:", final_result["errors"])

            if final_result.get("invalid_rows"):
                st.write("Invalid row counts:", final_result["invalid_rows"])

    return True


# Each uploader is independent. Uploading one dataset is not mandatory for the others.
sales_uploaded = render_dataset_uploader(
    dataset_key="sales",
    dataset_label="Sales",
    table_name="sales",
    processor=process_sales_file,
    standard_schema=SALES_SCHEMA,
)

st.divider()

inventory_uploaded = render_dataset_uploader(
    dataset_key="inventory",
    dataset_label="Inventory",
    table_name="inventory",
    processor=process_inventory_file,
    standard_schema=INVENTORY_SCHEMA,
)

st.divider()

orders_uploaded = render_dataset_uploader(
    dataset_key="orders",
    dataset_label="Orders",
    table_name="orders",
    processor=process_orders_file,
    standard_schema=ORDERS_SCHEMA,
)

any_file_uploaded = sales_uploaded or inventory_uploaded or orders_uploaded

registered = bool(st.session_state.get("registered_tables"))

step_ph.markdown(
    stepper_html(3 if registered else 2 if any_file_uploaded else 1),
    unsafe_allow_html=True,
)


# ------------------------------------------ Step 3: ask (same page, below step 2)
if registered:

    st.divider()

    st.subheader("Step 3: Ask Your Business Question")

    question = st.text_input(
        "Enter your question",
        placeholder="Which product generated the highest revenue? Show it as a chart.",
    )

    if st.button("Generate Answer"):

        if question.strip():
            # Same question on the same registered data = instant answer.
            cache = st.session_state.setdefault("answer_cache", {})
            cache_key = (question.strip().lower(), st.session_state.get("data_version", 0))

            if cache_key in cache:
                out = dict(cache[cache_key])
                out["cached"] = True
                out["seconds"] = 0.0
                pipe_ph.markdown(pipeline_html(out["states"]), unsafe_allow_html=True)
            else:
                with st.spinner("Your agents are working on it..."):
                    out = run_pipeline(question, pipe_ph)
                if out["sql"].get("status") == "success":  # never cache failures
                    cache[cache_key] = out

            st.session_state["last_out"] = out
            st.session_state["last_states"] = out["states"]
            st.session_state.setdefault("runs", []).append({
                "Run": f"#{len(st.session_state.get('runs', [])) + 1:04d}",
                "Question": question,
                "Agents": "cached" if out.get("cached") else ", ".join(out["agents"]),
                "Time (s)": out["seconds"],
                "Status": "Completed" if out["sql"].get("status") == "success" else "Failed",
            })
        else:
            st.warning("Please enter a question.")

    if st.session_state.get("last_out"):
        render_result(st.session_state["last_out"])

    with st.expander("Agent trace: all runs"):
        runs = st.session_state.get("runs", [])
        if runs:
            st.dataframe(pd.DataFrame(runs[::-1]), use_container_width=True, hide_index=True)
        else:
            st.write("No runs yet. Ask a question to see which agents ran and how long they took.")

# ------------------------------------------------- KPI row (filled last)
with kpi_ph.container():
    runs = st.session_state.get("runs", [])
    connected = sum(1 for _, _, fn in AGENTS if fn)
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Tables registered", len(st.session_state["registered_tables"]) if registered else "—")
    k2.metric("Total rows", f"{st.session_state.get('registered_rows', 0):,}" if registered else "—")
    k3.metric("Questions asked", len(runs) if runs else "—")
    k4.metric("Agents connected", f"{connected} of {len(AGENTS)}")