# -*- coding: utf-8 -*-
import streamlit as st

def inject_rtl_and_theme():
    """
    Global RTL + Persian-first typography + ultra-modern theme.
    - Fonts: Vazirmatn (Google), Noto Naskh Arabic (Google), Shabnam (jsDelivr) + safe system fallbacks
    - Modern tabs, inputs, buttons, toggles, uploader, tooltips
    - Soft layered background with subtle gradients
    - Responsive table wrapper (.table-wrap) so wide tables never overflow cards
    """
    st.set_page_config(
        page_title="PAMCo Inventory",
        layout="wide",
        page_icon="🟣"
    )

    st.markdown("""
    <!-- Preconnect & load fonts -->
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Vazirmatn:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
    <link href="https://fonts.googleapis.com/css2?family=Noto+Naskh+Arabic:wght@400;600;700&display=swap" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/gh/rastikerdar/shabnam-font@v5.0.1/dist/font-face.css" rel="stylesheet">

    <style>
    :root{
      --pam-primary:#7C3AED;
      --pam-primary-2:#2563EB;
      --pam-emerald:#10B981;
      --pam-amber:#F59E0B;
      --pam-rose:#EF4444;
      --pam-slate:#6B7280;
      --pam-card:#ffffff;
      --pam-border:#e9edf4;
      --pam-bg:#f7f8fc;
      --pam-heading:#0f172a;
      --pam-text:#1f2937;
      --pam-muted:#64748b;
      --pam-ring: 0 0 0 3px rgba(124,58,237,.18);
    }

    html, body, [class*="css"] { direction: rtl; text-align: right; }

    /* ---------- Global font override (Persian-first) ---------- */
    .stApp, .stApp * {
      font-family:
        "Vazirmatn","Shabnam","Noto Naskh Arabic",
        ui-sans-serif, system-ui, -apple-system, "Segoe UI",
        "Helvetica Neue", Arial, "Noto Sans", "Liberation Sans", sans-serif,
        "Apple Color Emoji","Segoe UI Emoji","Segoe UI Symbol" !important;
      -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale;
      font-feature-settings: "kern","liga","clig","calt";
    }

    /* ---------- Canvas & container ---------- */
    .stApp {
      background:
        radial-gradient(1100px 520px at 100% -10%, #eef2ff 0%, transparent 60%),
        radial-gradient(1100px 520px at 0% 110%, #ecfdf5 0%, transparent 60%),
        var(--pam-bg);
      color: var(--pam-text);
    }
    .block-container { padding-top: 14px; max-width: 1400px; }

    /* ---------- Headings ---------- */
    h1,h2,h3,h4,h5,h6 {
      color: var(--pam-heading);
      letter-spacing: .1px;
      line-height: 1.35;
      margin: 0 0 .5rem 0;
    }
    h1 { font-weight: 800; font-size: 2rem; }
    h2 { font-weight: 700; font-size: 1.35rem; }
    h3 { font-weight: 700; font-size: 1.12rem; }

    /* ---------- Inputs & controls ---------- */
    .stTextInput input,
    .stNumberInput input,
    .stTextArea textarea,
    .stDateInput input,
    .stSelectbox [data-baseweb="select"],
    .stMultiSelect [data-baseweb="select"] {
      border-radius: 12px !important;
      border: 1px solid var(--pam-border) !important;
      box-shadow: none !important;
      background: #fff !important;
      transition: box-shadow .2s ease, border-color .2s ease;
      font-weight: 400 !important;
    }
    .stTextInput input:focus,
    .stNumberInput input:focus,
    .stTextArea textarea:focus,
    .stDateInput input:focus,
    .stSelectbox [data-baseweb="select"]:focus-within,
    .stMultiSelect [data-baseweb="select"]:focus-within {
      border-color: transparent !important;
      box-shadow: var(--pam-ring) !important;
      outline: none !important;
    }

    /* Radio & checkbox & toggle */
    .stRadio > div[role="radiogroup"] > label, .stCheckbox label { font-weight: 500; }
    [data-baseweb="switch"] {
      outline: none; border-radius: 999px; background: #e5e7eb;
      transition: background .2s ease, box-shadow .2s ease;
    }
    [data-baseweb="switch"][aria-checked="true"]{
      background: linear-gradient(135deg, var(--pam-primary), var(--pam-primary-2));
      box-shadow: 0 6px 16px rgba(124,58,237,.25);
    }

    /* File uploader */
    [data-testid="stFileUploader"] section div {
      border: 1px dashed var(--pam-border) !important;
      border-radius: 14px !important;
      background: #fff;
    }

    /* Download button */
    .stDownloadButton>button{
      border-radius: 12px !important;
      border: 1px solid var(--pam-border) !important;
      background:#fff !important;
      color: var(--pam-primary) !important;
      font-weight:700 !important;
      box-shadow: 0 6px 16px rgba(2,6,23,.06) !important;
    }
    .stDownloadButton>button:hover{ filter:brightness(.98); transform:translateY(-1px); transition:all .2s ease; }

    /* ---------- Buttons ---------- */
    .stButton>button{
      background: linear-gradient(135deg, var(--pam-primary), var(--pam-primary-2)) !important;
      color: #fff !important; border: none !important;
      border-radius: 12px !important; padding: .7rem 1.1rem !important;
      box-shadow: 0 10px 26px rgba(124,58,237,.32) !important; font-weight: 700 !important;
    }
    .stButton>button:hover{ filter:brightness(.98); transform:translateY(-1px); transition:all .2s ease; }

    /* ---------- Tabs — ultra-modern ---------- */
    .stTabs [data-baseweb="tab-list"] {
      gap: 10px; border-bottom: 1px solid #e5e7eb; padding-top: 2px;
    }
    .stTabs [data-baseweb="tab"] {
      background: #fff;
      border: 1px solid #e5e7eb; border-bottom: none;
      border-top-left-radius: 14px; border-top-right-radius: 14px;
      padding: 10px 16px; font-weight: 700; color: #334155;
      box-shadow: 0 8px 20px rgba(2,6,23,.06);
      transition: transform .15s ease, box-shadow .15s ease, color .15s ease;
    }
    .stTabs [data-baseweb="tab"]:hover { transform: translateY(-2px); color: #111827; }
    .stTabs [aria-selected="true"] {
      background: linear-gradient(135deg, var(--pam-primary), var(--pam-primary-2));
      color: #fff !important; border-color: transparent;
      box-shadow: 0 14px 28px rgba(124,58,237,.25);
    }

    /* ---------- Hero ---------- */
    @keyframes gradientShift { 0%{background-position:0% 50%} 50%{background-position:100% 50%} 100%{background-position:0% 50%} }
    .hero{
      background: linear-gradient(120deg,#7C3AED,#2563EB,#14B8A6);
      background-size:300% 300%; animation:gradientShift 14s ease infinite;
      color:#fff; border-radius:20px; padding:26px 22px; margin-bottom:18px;
      box-shadow:0 18px 40px rgba(82,74,255,.22);
    }
    .hero h1{ margin:0 0 6px 0; font-size:32px; font-weight:800; letter-spacing:.2px;}
    .hero p{ margin:0; opacity:.98; font-weight:400;}

    /* ---------- Card ---------- */
    .card{
      background:var(--pam-card); border-radius:16px; padding:18px;
      border:1px solid var(--pam-border);
      box-shadow:0 12px 30px rgba(2,6,23,.06); margin-bottom:16px;
    }
    .card h3{ margin-top:0; font-weight:700; font-size:18px; color:var(--pam-heading); }

    /* ---------- KPI mini cards ---------- */
    .kpi{
      background:#ffffff; border-radius:14px; padding:14px 16px;
      border:1px solid var(--pam-border);
      box-shadow:0 10px 24px rgba(2,6,23,.05);
      display:flex; flex-direction:column; gap:6px; min-height:88px;
    }
    .kpi .value{ font-weight:800 !important; font-size:24px; color:var(--pam-heading); letter-spacing:-.3px; }
    .kpi .label{ font-size:12px; color:var(--pam-muted); }
    .kpi.ok{ border-inline-start:4px solid var(--pam-emerald); }
    .kpi.warn{ border-inline-start:4px solid var(--pam-amber); }
    .kpi.danger{ border-inline-start:4px solid var(--pam-rose); }

    /* ---------- Badges & Pills ---------- */
    .badge{ display:inline-block; padding:.28rem .66rem; border-radius:999px; color:#fff; font-size:.82rem; margin-left:.4rem; }
    .crit{ background:var(--pam-rose);} .maj{ background:var(--pam-amber);} .min{ background:#9CA3AF;}
    .pill{ display:inline-block; padding:.28rem .66rem; border-radius:999px; background:#eef2ff; color:#3730A3; font-size:.82rem; margin:.2rem .3rem 0 0; border:1px solid #e5e7eb;}

    /* ---------- Responsive Tables ---------- */
    .card .table-wrap{
      overflow-x: auto;
      -webkit-overflow-scrolling: touch;
      width: 100%;
    }
    .card .table-wrap table{
      width: 100%;
      border-collapse: separate;
      border-spacing: 0;
      table-layout: auto; /* let columns size naturally */
    }
    .card .table-wrap th,
    .card .table-wrap td{
      white-space: nowrap;           /* keep one line; horizontal scroll if needed */
      padding: .55rem .7rem;
    }
    .card .table-wrap thead th{ background:#eef2ff; font-weight:700; }
    .card .table-wrap thead th:first-child { border-top-right-radius: 10px; }
    .card .table-wrap thead th:last-child  { border-top-left-radius: 10px; }
    .card .table-wrap tbody tr:nth-child(odd){ background:#fafafa; }

    /* ---------- Divider ---------- */
    .divider{ height:1px; width:100%; background:linear-gradient(90deg,transparent,#e9edf4,transparent); margin:8px 0 12px; }

    /* ---------- Tooltip (help text) ---------- */
    [data-baseweb="tooltip"]{
      max-width: 480px;
      background: #111827 !important;
      color:#fff !important;
      border-radius: 10px !important;
      padding: 10px 12px !important;
      font-size: .9rem !important;
      box-shadow: 0 12px 28px rgba(2,6,23,.25) !important;
      border: none !important;
    }

    /* ---------- Plotly tweaks (tick legibility) ---------- */
    .js-plotly-plot .xtick text, .js-plotly-plot .ytick text{
      font-family: "Vazirmatn",sans-serif !important; font-size:12px !important;
    }
    .js-plotly-plot .plotly .main-svg{ direction: ltr !important; } /* avoid rtl issues inside svg */

    /* ---------- Scrollbar (subtle) ---------- */
    ::-webkit-scrollbar{ width: 10px; height: 10px; }
    ::-webkit-scrollbar-thumb{ background: #cfd8e3; border-radius: 999px; }
    ::-webkit-scrollbar-thumb:hover{ background: #b8c2d6; }
    </style>
    """, unsafe_allow_html=True)


def hero(title: str, subtitle: str = "", actions_html: str = None):
    """Gradient hero. If subtitle is empty, don't render <p> to keep spacing tight."""
    sub = f"<p>{subtitle}</p>" if (subtitle and subtitle.strip()) else ""
    actions = f"<div style='margin-top:10px'>{actions_html}</div>" if actions_html else ""
    st.markdown(f"""<div class="hero"><h1>{title}</h1>{sub}{actions}</div>""", unsafe_allow_html=True)


def card(title: str, body_html: str):
    """Primary card with title and arbitrary HTML body."""
    st.markdown(f"""<div class="card"><h3>{title}</h3>{body_html}</div>""", unsafe_allow_html=True)


def severity_badge(sev: str) -> str:
    """Return HTML badge for severity CRITICAL/MAJOR/MINOR."""
    s = (sev or "").upper()
    if s == "CRITICAL": cls, label = "crit","CRITICAL"
    elif s == "MAJOR":  cls, label = "maj","MAJOR"
    else:              cls, label = "min","MINOR"
    return f'<span class="badge {cls}">{label}</span>'


def kpi(label: str, value: str, tone: str = "ok"):
    """Small KPI card with tone: ok | warn | danger"""
    tone = (tone or "ok").lower()
    tone_cls = "ok" if tone not in ("ok","warn","danger") else tone
    st.markdown(f"""
      <div class="kpi {tone_cls}">
        <div class="value">{value}</div>
        <div class="label">{label}</div>
      </div>
    """, unsafe_allow_html=True)


def divider():
    """Subtle divider line to separate sections."""
    st.markdown("""<div class="divider"></div>""", unsafe_allow_html=True)
