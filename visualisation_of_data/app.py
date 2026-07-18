import hashlib
import io
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image

from analysis import compute_stats, filter_by_altitude, top_hotspots
from buildings_loader import load_buildings
from data_loader import (
    SENSOR_COLS,
    SENSOR_META,
    available_categories,
    sensor_label,
    sensor_unit,
    sensors_for_category,
)
from map_layers import build_deck
from weather_loader import enrich_with_weather, get_current_weather, weather_code_label


_LOGO = Image.open(Path(__file__).parent / "airtum.png")

st.set_page_config(
    page_title="AIRTUM Tracking",
    page_icon=_LOGO,
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
#MainMenu, footer, header[data-testid="stHeader"] { display:none !important; }
section[data-testid="stSidebar"],
button[data-testid="collapsedControl"] { display:none !important; }
.block-container { padding:0 !important; max-width:100% !important; }

[data-testid="stHorizontalBlock"] > div:first-child {
    border-right:1px solid rgba(255,255,255,0.07);
    padding:12px 10px 24px !important;
    background:linear-gradient(180deg,#07090f,#0d1117);
}
[data-testid="stHorizontalBlock"] > div:last-child { padding:0 !important; }

.sec-lbl {
    display:block; margin:10px 0 3px;
    color:#484f58; font-size:8px; font-weight:700;
    text-transform:uppercase; letter-spacing:0.12em;
}
.sec-div { border:none; border-top:1px solid rgba(255,255,255,0.06); margin:8px 0 1px; }

.warn-bar {
    background:rgba(210,153,34,0.10); border:1px solid rgba(210,153,34,0.28);
    border-radius:6px; padding:5px 12px; font-size:11px; color:#c9943a;
    margin-bottom:5px; line-height:1.4;
}

.wx-card {
    background:rgba(255,255,255,0.03); border:1px solid rgba(255,255,255,0.07);
    border-radius:10px; padding:7px 9px; margin-top:3px;
}
.wx-loc  { color:#4493f8; font-size:10px; font-weight:700; }
.wx-grid { display:grid; grid-template-columns:1fr 1fr; gap:3px 8px; margin-top:4px; }
.wx-ilbl { color:#8b949e; font-size:7.5px; text-transform:uppercase; }
.wx-ival { color:#e6edf3; font-size:12px; font-weight:700; line-height:1.2; }
.wx-src  { color:#484f58; font-size:7.5px; text-align:right; margin-top:2px; }

div[data-testid="stRadio"] > label { display:none; }
div[data-testid="stRadio"] div[role="radiogroup"] { gap:0; }
div[data-testid="stRadio"] label[data-baseweb="radio"] {
    padding:3px 5px; border-radius:5px; margin:1px 0; font-size:11px !important; }
div[data-testid="stRadio"] label[data-baseweb="radio"]:hover {
    background:rgba(255,255,255,0.05); }

div[data-testid="stSelectbox"] > label { display:none; }
div[data-testid="stCheckbox"] label  { font-size:11px !important; }
div[data-testid="stFileUploader"] > label { display:none; }

div[data-testid="metric-container"] {
    background:rgba(255,255,255,0.03); border:1px solid rgba(255,255,255,0.07);
    border-radius:10px; padding:7px 10px;
}
div[data-testid="metric-container"] label {
    color:#8b949e !important; font-size:10px !important; }
div[data-testid="metric-container"] [data-testid="stMetricValue"] {
    color:#e6edf3 !important; font-size:14px !important; font-weight:700 !important; }
</style>
""", unsafe_allow_html=True)


# ── HUD (injected into pydeck iframe) ────────────────────────────────────────
_HUD_CSS = """
<style>
:root {
  --gb:#0d1117cc; --gbf:blur(24px) saturate(160%) brightness(108%);
  --gbr:1px solid rgba(255,255,255,0.10);
  --gbs:0 8px 32px rgba(0,0,0,0.6),inset 0 1px 0 rgba(255,255,255,0.06);
  --r:14px; --t:#e6edf3; --m:#8b949e; --a:#4493f8;
  --f:-apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI",system-ui,sans-serif;
}
body{margin:0;overflow:hidden;}
#hud{position:fixed;inset:0;pointer-events:none;z-index:999;font-family:var(--f);}
#hud>*{pointer-events:auto;}

#stats-bar{
  position:fixed;top:12px;left:50%;transform:translateX(-50%);
  background:var(--gb);backdrop-filter:var(--gbf);-webkit-backdrop-filter:var(--gbf);
  border:var(--gbr);border-radius:var(--r);box-shadow:var(--gbs);
  display:flex;align-items:stretch;white-space:nowrap;
}
.s-pill{padding:8px 14px;display:flex;flex-direction:column;align-items:center;
  gap:2px;min-width:80px;max-width:140px;text-align:center;}
.s-sep{width:1px;background:rgba(255,255,255,0.07);align-self:stretch;flex-shrink:0;}
.s-lbl{color:var(--m);font-size:7px;text-transform:uppercase;letter-spacing:0.10em;
  white-space:normal;line-height:1.3;}
.s-val{color:var(--t);font-size:16px;font-weight:700;line-height:1.1;}

#right-stack{position:fixed;top:12px;right:12px;display:flex;flex-direction:column;gap:8px;}
#hotspot-panel,#legend-panel{
  background:var(--gb);backdrop-filter:var(--gbf);-webkit-backdrop-filter:var(--gbf);
  border:var(--gbr);border-radius:var(--r);box-shadow:var(--gbs);
  padding:12px 14px;min-width:210px;
}
.panel-title{color:var(--m);font-size:8px;text-transform:uppercase;
  letter-spacing:0.12em;margin-bottom:8px;font-weight:600;}
.hs-table{width:100%;border-collapse:collapse;font-size:11px;}
.hs-table th{color:var(--m);font-weight:500;text-align:left;
  padding:0 8px 5px 0;border-bottom:1px solid rgba(255,255,255,0.07);
  font-size:8px;text-transform:uppercase;letter-spacing:0.08em;}
.hs-table td{color:var(--t);padding:4px 8px 4px 0;
  border-bottom:1px solid rgba(255,255,255,0.04);}
.hs-rank{color:var(--m)!important;font-size:10px;width:18px;}
.hs-val{color:var(--a)!important;font-weight:700;}
.hs-coord{color:var(--m)!important;font-size:10px;font-variant-numeric:tabular-nums;}

.leg-name{color:var(--t);font-size:11px;font-weight:600;margin-bottom:1px;}
.leg-unit{color:var(--m);font-size:9px;margin-bottom:5px;}
.leg-bar{
  height:10px;border-radius:4px;margin:4px 0;
  background:linear-gradient(to right,
    rgba(0,0,180,.9) 0%,rgba(0,100,255,.9) 20%,rgba(0,210,140,.9) 40%,
    rgba(255,230,0,.9) 60%,rgba(255,120,0,.9) 80%,rgba(210,0,0,.9) 100%);
}
.leg-labels{display:flex;justify-content:space-between;font-size:9px;color:var(--m);margin-top:2px;}
.leg-values{display:flex;justify-content:space-between;font-size:10px;color:var(--t);
  font-variant-numeric:tabular-nums;margin-top:1px;}

#count-badge{
  position:fixed;bottom:12px;left:12px;
  background:var(--gb);backdrop-filter:var(--gbf);-webkit-backdrop-filter:var(--gbf);
  border:var(--gbr);border-radius:10px;box-shadow:var(--gbs);
  padding:5px 12px;color:var(--m);font-size:10px;
}
</style>
"""


def _hud_html(stats: dict, hotspots: pd.DataFrame, sensor: str, n: int) -> str:
    unit  = sensor_unit(sensor)
    u     = f" {unit}" if unit else ""
    sname = SENSOR_META[sensor][0] if sensor in SENSOR_META else sensor
    sdesc = SENSOR_META[sensor][1] if sensor in SENSOR_META else ""

    def pill(lbl, val):
        return (
            f'<div class="s-pill">'
            f'<span class="s-lbl">{lbl}</span>'
            f'<span class="s-val">{val}</span>'
            f'</div>'
        )

    sep   = '<div class="s-sep"></div>'
    pills = ""
    if stats:
        pills = (
            pill("Average",       f"{stats['mean']:.2f}{u}") + sep +
            pill("Maximum",       f"{stats['max']:.2f}{u}")  + sep +
            pill("Minimum",       f"{stats['min']:.2f}{u}")  + sep +
            pill("Std deviation", f"{stats['std']:.2f}{u}")  + sep +
            pill("Measurements",  f"{n:,} pts")
        )

    rows = ""
    for rank, (_, row) in enumerate(hotspots.iterrows(), 1):
        rows += (
            f'<tr><td class="hs-rank">{rank}</td>'
            f'<td class="hs-val">{row[sensor]:.2f}</td>'
            f'<td class="hs-coord">{row["latitude"]:.4f}</td>'
            f'<td class="hs-coord">{row["longitude"]:.4f}</td></tr>'
        )

    hs = (
        '<div id="hotspot-panel">'
        '<div class="panel-title">Top Hotspots</div>'
        '<table class="hs-table"><thead><tr>'
        '<th>#</th><th>Value</th><th>Lat</th><th>Lon</th>'
        f'</tr></thead><tbody>{rows}</tbody></table></div>'
    ) if not hotspots.empty else ""

    lo = f"{stats['min']:.2f}{u}" if stats else "—"
    hi = f"{stats['max']:.2f}{u}" if stats else "—"
    leg = (
        f'<div id="legend-panel">'
        f'<div class="panel-title">Data legend</div>'
        f'<div class="leg-name">{sname}</div>'
        f'<div class="leg-unit">{sdesc} · {unit}</div>'
        f'<div class="leg-bar"></div>'
        f'<div class="leg-labels"><span>Low</span><span>High</span></div>'
        f'<div class="leg-values"><span>{lo}</span><span>{hi}</span></div>'
        f'</div>'
    )

    return (
        f'<div id="hud">'
        f'<div id="stats-bar">{pills}</div>'
        f'<div id="right-stack">{hs}{leg}</div>'
        f'<div id="count-badge">{n:,} measurements &nbsp;·&nbsp; Heilbronn, DE</div>'
        f'</div>'
    )


def _render_map(
    df, sensor, show_heatmap, show_scatter, show_path,
    radius, intensity, stats, hotspots, buildings=None, threshold=None, height=820,
):
    deck = build_deck(
        df, sensor,
        show_heatmap=show_heatmap, show_scatter=show_scatter, show_path=show_path,
        heatmap_radius=radius, heatmap_intensity=intensity,
        buildings=buildings, threshold=threshold,
    )
    html = deck.to_html(as_string=True)
    html = html.replace("</head>", _HUD_CSS + "</head>")
    html = html.replace("</body>", _hud_html(stats, hotspots, sensor, len(df)) + "</body>")
    components.html(html, height=height, scrolling=False)


def _filter_by_time(df: pd.DataFrame, time_range: str) -> pd.DataFrame:
    if "timestamp" not in df.columns or time_range in ("Current flight", "All measurements"):
        return df
    ts  = df["timestamp"].dropna()
    now = ts.max()
    deltas = {
        "Last 24 hours": pd.Timedelta(hours=24),
        "Last 7 days":   pd.Timedelta(days=7),
        "Last 30 days":  pd.Timedelta(days=30),
    }
    if time_range in deltas:
        return df[df["timestamp"] >= now - deltas[time_range]].reset_index(drop=True)
    return df


def _charts_view(df: pd.DataFrame, sensor: str, time_range: str) -> None:
    unit  = sensor_unit(sensor)
    label = sensor_label(sensor)
    sname = SENSOR_META[sensor][0] if sensor in SENSOR_META else sensor

    if "timestamp" not in df.columns or df["timestamp"].isna().all():
        st.info("A `timestamp` column is required for chart view.")
        return

    cdf = df[["timestamp", sensor]].dropna().sort_values("timestamp")
    if cdf.empty:
        st.warning("No data for the selected sensor and time range.")
        return

    if cdf["timestamp"].dt.date.nunique() > 1:
        cdf["period"] = cdf["timestamp"].dt.date.astype(str)
        g = cdf.groupby("period")[sensor].agg(["mean", "min", "max"]).reset_index()
        x, y_act, y_base = g["period"], g["mean"], [g["mean"].mean()] * len(g)
        xl, bn, an = "Date", "Flight average (baseline)", "Daily average"
    else:
        cdf = cdf.copy()
        cdf["baseline"] = cdf[sensor].rolling(12, center=True, min_periods=1).mean()
        x, y_act, y_base = cdf["timestamp"].dt.strftime("%H:%M"), cdf[sensor], cdf["baseline"]
        xl, bn, an = "Time", "Rolling average (baseline)", "Actual measurement"

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x, y=y_base, mode="lines+markers", name=bn,
        line=dict(color="#4493f8", width=2.5),
        marker=dict(symbol="diamond", size=7, color="#4493f8")))
    fig.add_trace(go.Scatter(x=x, y=y_act, mode="lines+markers", name=an,
        line=dict(color="#e05c5c", width=2.5),
        marker=dict(symbol="square", size=7, color="#e05c5c")))

    yt = f"{label} ({unit})" if unit else label
    fig.update_layout(
        title=dict(text=f"{sname} — {time_range}", font=dict(size=17, color="#e6edf3"), x=0.03),
        plot_bgcolor="#111820", paper_bgcolor="#0d1117", font=dict(color="#c9d1d9"),
        margin=dict(l=70, r=40, t=64, b=64), height=460,
        legend=dict(x=0.98, y=0.97, xanchor="right", yanchor="top",
                    bgcolor="rgba(13,17,23,0.85)",
                    bordercolor="rgba(255,255,255,0.18)", borderwidth=1),
        xaxis=dict(title=xl, showgrid=True, gridcolor="rgba(255,255,255,0.06)",
                   showline=True, linecolor="rgba(255,255,255,0.15)", zeroline=False),
        yaxis=dict(title=yt, showgrid=True, gridcolor="rgba(255,255,255,0.10)",
                   showline=True, linecolor="rgba(255,255,255,0.15)", zeroline=False),
        hovermode="x unified",
    )
    st.plotly_chart(fig, use_container_width=True)


# ── Sample / demo data ────────────────────────────────────────────────────────
_DEMO_PATH    = Path(__file__).parent / "demo_flight.csv"
_SAMPLE_PATH  = Path(__file__).parent / "sample_flight.csv"
_LOADER_HASH  = hashlib.md5((Path(__file__).parent / "data_loader.py").read_bytes()).hexdigest()[:8]


def _generate_demo() -> pd.DataFrame:
    from data_loader import load_csv as _lcsv
    rng  = np.random.default_rng(42)
    n    = 150
    t    = np.linspace(0, 2 * np.pi, n)
    lat  = 49.1427 + 0.014 * np.sin(t) + 0.003 * np.sin(3 * t) + rng.normal(0, 0.0003, n)
    lon  = 9.2109  + 0.020 * np.cos(t) + 0.004 * np.cos(2 * t) + rng.normal(0, 0.0004, n)
    alt  = 85 + 15 * np.sin(t * 4) + rng.normal(0, 1.5, n)
    ts   = pd.date_range("2024-06-15 09:00:00", periods=n, freq="30s")
    pm25 = np.clip(10 + 12 * np.sin(t * 2.5) + rng.normal(0, 2.5, n), 0, 75)
    return pd.DataFrame({
        "timestamp":   ts,
        "latitude":    lat.round(6),
        "longitude":   lon.round(6),
        "altitude":    alt.round(1),
        "pm25":        pm25.round(2),
        "pm10":        np.clip(pm25 * rng.uniform(1.3, 1.9, n), 0, 120).round(2),
        "radiation":   np.clip(0.11 + 0.06 * np.cos(t * 1.5) + rng.normal(0, 0.008, n), 0.05, 0.9).round(4),
        "co2":         np.clip(410 + 30 * np.sin(t * 1.2) + rng.normal(0, 5, n), 380, 600).round(1),
        "temperature": np.clip(22 + 4 * np.sin(t) + rng.normal(0, 0.5, n), 12, 38).round(1),
        "humidity":    np.clip(55 + 12 * np.cos(t * 1.3) + rng.normal(0, 2, n), 20, 100).round(1),
    })


@st.cache_data
def _demo_df() -> pd.DataFrame:
    from data_loader import load_csv as _lcsv
    return _lcsv(_DEMO_PATH) if _DEMO_PATH.exists() else _generate_demo()


@st.cache_data
def _load_bytes(data: bytes, _name: str, lv: str = "") -> pd.DataFrame:
    from data_loader import load_csv as _lcsv
    return _lcsv(io.BytesIO(data))


def _sample_csv_bytes() -> bytes:
    if _SAMPLE_PATH.exists():
        return _SAMPLE_PATH.read_bytes()
    df = _generate_demo().head(60)
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return buf.getvalue().encode()


# ── Session state ─────────────────────────────────────────────────────────────
for _k, _v in [("_view", "map"), ("_cat", "Pollution"), ("_sensor", "pm25")]:
    if _k not in st.session_state:
        st.session_state[_k] = _v


# ════════════════════════════════════════════════════════════════════════════
# Phase 1 — Load data from previous widget state (no UI rendered yet)
# ════════════════════════════════════════════════════════════════════════════
_ss_file = st.session_state.get("_upload")
_ss_demo = st.session_state.get("_demo", True)

_fbytes = None
if _ss_file is not None:
    try:
        _fbytes = _ss_file.getvalue()
    except Exception:
        _fbytes = None

if _fbytes is not None:
    df_raw = _load_bytes(_fbytes, _ss_file.name, _LOADER_HASH)
elif _ss_demo:
    df_raw = _demo_df()
else:
    df_raw = None

if df_raw is not None and not df_raw.empty:
    with st.spinner("Fetching weather data for flight date…"):
        df_raw = enrich_with_weather(df_raw)

wx_live = get_current_weather()

_missing = sorted(SENSOR_COLS - set(df_raw.columns)) if df_raw is not None else []
avail_cats = available_categories(df_raw) if df_raw is not None else []

if avail_cats:
    if st.session_state["_cat"] not in avail_cats:
        st.session_state["_cat"] = avail_cats[0]
    _catsens = sensors_for_category(st.session_state["_cat"], df_raw)
    if not _catsens:
        _catsens = [s for c in avail_cats for s in sensors_for_category(c, df_raw)]
    if st.session_state["_sensor"] not in _catsens:
        st.session_state["_sensor"] = _catsens[0] if _catsens else "pm25"


# ════════════════════════════════════════════════════════════════════════════
# Phase 2 — Compact top warning bar
# ════════════════════════════════════════════════════════════════════════════
if _missing:
    _names = [SENSOR_META[s][0] if s in SENSOR_META else s for s in _missing]
    st.markdown(
        f'<div class="warn-bar">Unavailable optional sensors: '
        f'<strong>{", ".join(_names)}</strong> — see "Data warnings" in the sidebar.</div>',
        unsafe_allow_html=True,
    )


# ════════════════════════════════════════════════════════════════════════════
# Phase 3 — Two-column layout
# ════════════════════════════════════════════════════════════════════════════
left_col, main_col = st.columns([1, 3], gap="small")

with left_col:

    # Title
    st.image(_LOGO, use_container_width=True)
    st.markdown(
        '<div style="color:#484f58;font-size:10px;margin-bottom:6px;margin-top:-4px">'
        'UAV Environmental Monitor</div>',
        unsafe_allow_html=True,
    )

    # View mode
    st.markdown('<span class="sec-lbl">View mode</span>', unsafe_allow_html=True)
    if st.button("3D Map", use_container_width=True,
                 type="primary" if st.session_state["_view"] == "map" else "secondary"):
        st.session_state["_view"] = "map"
        st.rerun()
    if st.button("Charts", use_container_width=True,
                 type="primary" if st.session_state["_view"] == "charts" else "secondary"):
        st.session_state["_view"] = "charts"
        st.rerun()
    view_mode = st.session_state["_view"]

    # Data source
    st.markdown('<hr class="sec-div"><span class="sec-lbl">Data source</span>',
                unsafe_allow_html=True)
    uploaded = st.file_uploader("Upload flight CSV", type=["csv"],
                                label_visibility="collapsed", key="_upload")
    use_demo = st.checkbox("Use demo data", value=(_ss_file is None and _ss_demo), key="_demo")

    st.download_button(
        "Download sample CSV",
        data=_sample_csv_bytes(),
        file_name="airtum_sample_flight.csv",
        mime="text/csv",
        use_container_width=True,
    )

    # Sensor category
    if avail_cats:
        st.markdown('<hr class="sec-div"><span class="sec-lbl">Sensor category</span>',
                    unsafe_allow_html=True)
        _ci  = avail_cats.index(st.session_state["_cat"])
        _ncat = st.radio("cat", avail_cats, index=_ci, label_visibility="collapsed")
        if _ncat != st.session_state["_cat"]:
            st.session_state["_cat"] = _ncat
            _f = sensors_for_category(_ncat, df_raw)
            st.session_state["_sensor"] = _f[0] if _f else st.session_state["_sensor"]
            st.rerun()
        cat     = st.session_state["_cat"]
        catsens = sensors_for_category(cat, df_raw)
        sensor  = catsens[0] if catsens else st.session_state["_sensor"]
        st.session_state["_sensor"] = sensor
    else:
        sensor = st.session_state["_sensor"]
        cat    = st.session_state["_cat"]

    # Map layers
    st.markdown('<hr class="sec-div"><span class="sec-lbl">Map layers</span>',
                unsafe_allow_html=True)
    show_buildings = st.checkbox("3D city buildings",  value=True)
    show_heatmap   = st.checkbox("Heatmap",            value=True)
    show_scatter   = st.checkbox("Measurement points", value=True)
    show_path      = st.checkbox("Flight path",        value=True)

    # Display options
    st.markdown('<hr class="sec-div"><span class="sec-lbl">Display options</span>',
                unsafe_allow_html=True)
    color_buildings = st.checkbox("Colour buildings by sensor values", value=False)

    # Filters
    st.markdown('<hr class="sec-div"><span class="sec-lbl">Filters</span>',
                unsafe_allow_html=True)
    TIME_RANGES = ["Current flight", "Last 24 hours", "Last 7 days",
                   "Last 30 days", "All measurements"]
    time_range = st.radio("tr", TIME_RANGES, label_visibility="collapsed")

    alt_range = None
    if df_raw is not None and "altitude" in df_raw.columns:
        _av = df_raw["altitude"].dropna()
        if not _av.empty and _av.min() < _av.max():
            st.markdown('<span style="color:#8b949e;font-size:9px">Altitude range (m)</span>',
                        unsafe_allow_html=True)
            alt_range = st.slider("alt", float(_av.min()), float(_av.max()),
                                  (float(_av.min()), float(_av.max())),
                                  step=1.0, label_visibility="collapsed")

    # Heatmap settings
    st.markdown('<hr class="sec-div"><span class="sec-lbl">Heatmap settings</span>',
                unsafe_allow_html=True)
    hm_radius    = st.slider("Radius (px)", 20, 200,  80)
    hm_intensity = st.slider("Intensity",  0.1, 5.0, 1.0, step=0.1)

    # Thresholds
    st.markdown('<hr class="sec-div"><span class="sec-lbl">Thresholds</span>',
                unsafe_allow_html=True)
    enable_thresh = st.checkbox("Enable threshold highlighting")
    thresh_val    = None

    # Live weather
    st.markdown('<hr class="sec-div"><span class="sec-lbl">Live weather</span>',
                unsafe_allow_html=True)
    if wx_live:
        cond = weather_code_label(wx_live.get("weather_code"))
        st.markdown(f"""
        <div class="wx-card">
          <div style="display:flex;justify-content:space-between;align-items:center">
            <span class="wx-loc">Heilbronn</span>
            <span style="color:#8b949e;font-size:8.5px">{cond}</span>
          </div>
          <div class="wx-grid">
            <div><div class="wx-ilbl">Temp</div><div class="wx-ival">{wx_live['temperature']} °C</div></div>
            <div><div class="wx-ilbl">Humidity</div><div class="wx-ival">{wx_live['humidity']} %</div></div>
            <div><div class="wx-ilbl">Rain</div><div class="wx-ival">{wx_live['precipitation']} mm</div></div>
            <div><div class="wx-ilbl">Wind</div><div class="wx-ival">{wx_live['wind_speed']} m/s</div></div>
          </div>
          <div class="wx-src">Open-Meteo</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.caption("Live weather unavailable")

    st.markdown(
        "<br><small style='color:#3a3f4a'>AIRTUM · TU München</small>",
        unsafe_allow_html=True,
    )

    # Data warnings — always last, collapsed
    if _missing:
        with st.expander("Data warnings", expanded=False):
            for s in _missing:
                lbl = SENSOR_META[s][0] if s in SENSOR_META else s
                st.write(f"- {lbl} column not found in CSV")


# ── No data — prompt in main area ────────────────────────────────────────────
if df_raw is None or df_raw.empty:
    with main_col:
        st.markdown("""
        <div style="padding:3rem;color:#8b949e">
          <h2 style="color:#e6edf3">AIRTUM UAV Environmental Monitor</h2>
          <p>Upload a CSV or enable <strong>Use demo data</strong> in the sidebar.</p>
          <p style="margin-top:1rem;font-size:0.85rem">
            <strong style="color:#e6edf3">Required columns:</strong>
            <code>latitude</code>, <code>longitude</code><br>
            <strong style="color:#e6edf3">Optional:</strong>
            <code>timestamp</code>, <code>altitude</code><br>
            <strong style="color:#e6edf3">Sensors:</strong>
            <code>pm25</code>, <code>pm10</code>, <code>co2</code>,
            <code>radiation</code>, <code>temperature</code>, <code>humidity</code>
          </p>
          <p style="margin-top:0.8rem;font-size:0.8rem">
            Download the sample CSV from the sidebar to see the expected format.
          </p>
        </div>""", unsafe_allow_html=True)
    st.stop()


# ── Apply filters ─────────────────────────────────────────────────────────────
df = df_raw.copy()
if alt_range is not None and "altitude" in df.columns:
    df = filter_by_altitude(df, alt_range[0], alt_range[1])
if df.empty:
    with main_col:
        st.warning("No data after applying filters.")
    st.stop()

if enable_thresh and sensor in df.columns:
    t_min, t_max = float(df[sensor].min()), float(df[sensor].max())
    if t_min < t_max:
        with left_col:
            thresh_val = st.slider(
                f"Threshold ({sensor_unit(sensor)})",
                t_min, t_max, round((t_min + t_max) / 2, 4),
                key=f"thr_{sensor}",
            )
    else:
        thresh_val = t_max

stats    = compute_stats(df, sensor)
hotspots = top_hotspots(df, sensor, n=10)


# ════════════════════════════════════════════════════════════════════════════
# Phase 4 — Main content
# ════════════════════════════════════════════════════════════════════════════
with main_col:

    # ── CHARTS ───────────────────────────────────────────────────────────────
    if view_mode == "charts":
        df_hist = _filter_by_time(df_raw, time_range)
        st.markdown(
            f"<div style='padding:1rem 1rem 0.5rem;color:#e6edf3;"
            f"font-size:15px;font-weight:700'>"
            f"Historical charts — {sensor_label(sensor)}</div>",
            unsafe_allow_html=True,
        )
        _charts_view(df_hist, sensor, time_range)

        others = [s for s in sensors_for_category(cat, df_raw)
                  if s != sensor and s in df_hist.columns]
        if others:
            cols = st.columns(min(len(others), 3))
            for col, s in zip(cols, others):
                s_st = compute_stats(df_hist, s)
                if not s_st:
                    continue
                u = sensor_unit(s)
                col.markdown(
                    f"<div style='background:rgba(255,255,255,0.03);"
                    f"border:1px solid rgba(255,255,255,0.07);"
                    f"border-radius:12px;padding:12px 14px'>"
                    f"<div style='color:#8b949e;font-size:9px;text-transform:uppercase'>"
                    f"{sensor_label(s)}</div>"
                    f"<div style='color:#e6edf3;font-size:20px;font-weight:700;margin:4px 0 2px'>"
                    f"{s_st['mean']:.2f}"
                    f"<span style='font-size:11px;color:#8b949e'> {u}</span></div>"
                    f"<div style='color:#8b949e;font-size:10px'>"
                    f"max {s_st['max']:.2f} · min {s_st['min']:.2f}</div></div>",
                    unsafe_allow_html=True,
                )

    # ── MAP ───────────────────────────────────────────────────────────────────
    else:
        buildings = None
        if show_buildings:
            with st.spinner("Loading Heilbronn 3D city model…"):
                buildings = load_buildings()
            if buildings is None:
                st.caption("3D buildings unavailable — Overpass API unreachable.")
            elif color_buildings:
                from map_layers import colored_buildings_geojson as _cbg
                buildings = _cbg(buildings, df, sensor)

        if sensor not in df.columns or df[sensor].dropna().empty:
            st.warning(f"No valid `{sensor}` values to display.")
        else:
            _render_map(
                df, sensor,
                show_heatmap, show_scatter, show_path,
                hm_radius, hm_intensity,
                stats, hotspots,
                buildings=buildings,
                threshold=thresh_val,
            )

        # Past measurements
        if time_range != "Current flight":
            df_hist = _filter_by_time(df_raw, time_range)
            st.markdown(
                f"<div style='padding:1rem 0 0.4rem;color:#e6edf3;"
                f"font-size:13px;font-weight:600'>"
                f"Past measurements — {time_range}</div>",
                unsafe_allow_html=True,
            )
            has_ts = "timestamp" in df_hist.columns and df_hist["timestamp"].notna().any()
            if not has_ts:
                st.info("A `timestamp` column is required for time-range analysis.")
            else:
                h_df   = df_hist[["timestamp", sensor]].dropna()
                n_days = h_df["timestamp"].dt.date.nunique() if not h_df.empty else 0
                if n_days > 1:
                    _charts_view(df_hist, sensor, time_range)
                h_st = compute_stats(df_hist, sensor) if sensor in df_hist.columns else {}
                if h_st:
                    unit  = sensor_unit(sensor)
                    c5    = st.columns(5)
                    for col, (lbl, val, cnt) in zip(c5, [
                        ("Average",       h_st["mean"],  False),
                        ("Maximum",       h_st["max"],   False),
                        ("Minimum",       h_st["min"],   False),
                        ("Std deviation", h_st["std"],   False),
                        ("Measurements",  h_st["count"], True),
                    ]):
                        col.metric(lbl, f"{int(val):,}" if cnt
                                   else f"{val:.2f} {unit}".strip())

        # Current flight sparkline
        if "timestamp" in df.columns and df["timestamp"].notna().any():
            cfd = df[["timestamp", sensor]].dropna().sort_values("timestamp")
            if not cfd.empty:
                st.markdown(
                    f"<div style='color:#8b949e;font-size:10px;"
                    f"text-transform:uppercase;letter-spacing:0.08em;margin-top:1rem'>"
                    f"{sensor_label(sensor)} over current flight</div>",
                    unsafe_allow_html=True,
                )
                fig2 = px.area(
                    cfd, x="timestamp", y=sensor,
                    labels={"timestamp": "Time", sensor: sensor_label(sensor)},
                    color_discrete_sequence=["#4493f8"],
                    template="plotly_dark",
                )
                fig2.update_layout(
                    plot_bgcolor="#0d1117", paper_bgcolor="#0d1117", font_color="#e6edf3",
                    margin=dict(l=16, r=16, t=8, b=8), height=180, showlegend=False,
                )
                fig2.update_traces(fill="tozeroy", line_width=1.5,
                                   fillcolor="rgba(68,147,248,0.15)")
                st.plotly_chart(fig2, use_container_width=True)

        with st.expander("Raw data preview"):
            st.dataframe(df.head(50), use_container_width=True)
