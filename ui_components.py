# -*- coding: utf-8 -*-
"""
ui_components.py — PAMCo-branded Streamlit UI helpers (RTL + Persian fonts + brand colors)

How to use in app.py (very top, before any other Streamlit call):
-----------------------------------------------------------------
from ui_components import configure_page, inject_pamco_theme
configure_page(page_title="دستیار مدیریت کالا و قطعات یدکی PAMCo", page_icon="🧰", wide=True)
inject_pamco_theme()  # inject CSS/RTL/fonts
-----------------------------------------------------------------
Then use: hero(...), card(...), kpi(...), divider(), severity_badge(...)
"""

import streamlit as st

# ---------- Page configuration (must be FIRST Streamlit call in app.py) ----------
def configure_page(page_title="PAMCo App", page_icon="🧰", wide=True):
    """Call this ONCE at the very beginning of app.py"""
    if st.session_state.get("_PAGE_CONFIG_DONE"):
        return
    st.set_page_config(
        page_title=page_title,
        page_icon=page_icon,
        layout="wide" if wide else "centered",
        initial_sidebar_state="expanded",
    )
    st.session_state["_PAGE_CONFIG_DONE"] = True


# ---------- Brand-aware CSS injection (no set_page_config here) ----------
def inject_pamco_theme():
    """
    PAMCo brand theme:
      - Primary navy:  #081820
      - Primary teal:  #043548
      - Accent orange: #ED4224
      - White:         #FFFFFF
    Includes: RTL, Persian-first typography, tabs, buttons, inputs, cards, tooltips, subtle background.
    """
    st.markdown(
        """
        <!-- Fonts -->
        <link rel="preconnect" href="https://fonts.googleapis.com">
        <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
        <link href="https://fonts.googleapis.com/css2?family=Vazirmatn:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
        <link href="https://fonts.googleapis.com/css2?family=Noto+Naskh+Arabic:wght@400;600;700&display=swap" rel="stylesheet">
        <link href="https://cdn.jsdelivr.net/gh/rastikerdar/shabnam-font@v5.0.1/dist/font-face.css" rel="stylesheet">

        <style>
        :root{
          /* PAMCo palette */
          --pam-navy:#ED4224;      /* title / strong text / dark backgrounds */
          --pam-teal:#ED4224;      /* primary controls */
          --pam-orange:#ED4224;    /* accent / active state */
          --pam-white:#FFFFFF;

          /* neutrals */
          --pam-text:#1f2937;
          --pam-muted:#6b7280;
          --pam-border:#e7ebf3;
          --pam-bg:#f7f8fc;

          /* effects */
          --pam-ring: 0 0 0 3px rgba(4,53,72,.18);    /* teal focus ring */
          --pam-shadow: 0 10px 26px rgba(8,24,32,.10);
        }

        html, body, [class*="css"] { direction: rtl; text-align: right; }

        /* Global font override (Persian-first) */
        .stApp, .stApp * {
          font-family:
            "Vazirmatn","Shabnam","Noto Naskh Arabic",
            ui-sans-serif, system-ui, -apple-system, "Segoe UI",
            "Helvetica Neue", Arial, "Noto Sans", "Liberation Sans", sans-serif,
            "Apple Color Emoji","Segoe UI Emoji","Segoe UI Symbol" !important;
          -webkit-font-smoothing: antialiased;
          -moz-osx-font-smoothing: grayscale;
        }

        /* App background */
        .stApp{
          background:
            radial-gradient(1100px 520px at 100% -10%, #eef2ff 0%, transparent 60%),
            radial-gradient(1100px 520px at 0% 110%, #ecfdf5 0%, transparent 60%),
            var(--pam-bg);
          color: var(--pam-text);
        }
        .block-container{ max-width: 1400px; padding-top: 12px; }

        /* Headings */
        h1,h2,h3,h4,h5,h6{
          color: var(--pam-navy);
          letter-spacing: .1px;
          line-height: 1.35;
          margin: 0 0 .6rem 0;
        }
        h1{ font-weight: 800; font-size: 2rem; }
        h2{ font-weight: 700; font-size: 1.35rem; }
        h3{ font-weight: 700; font-size: 1.12rem; }

        /* Inputs */
        .stTextInput input,
        .stNumberInput input,
        .stTextArea textarea,
        .stDateInput input,
        .stSelectbox [data-baseweb="select"],
        .stMultiSelect [data-baseweb="select"]{
          border-radius: 12px !important;
          border: 1px solid var(--pam-border) !important;
          background: #fff !important;
          box-shadow: none !important;
          transition: box-shadow .2s ease, border-color .2s ease;
        }
        .stTextInput input:focus,
        .stNumberInput input:focus,
        .stTextArea textarea:focus,
        .stDateInput input:focus,
        .stSelectbox [data-baseweb="select"]:focus-within,
        .stMultiSelect [data-baseweb="select"]:focus-within{
          border-color: transparent !important;
          box-shadow: var(--pam-ring) !important; /* teal focus */
          outline: none !important;
        }

        /* Switch / Checkbox / Radio */
        .stRadio > div[role="radiogroup"] > label, .stCheckbox label { font-weight: 500; }
        [data-baseweb="switch"]{
          border-radius: 999px;
          background: #e5e7eb;
          transition: background .2s ease, box-shadow .2s ease;
        }
        [data-baseweb="switch"][aria-checked="true"]{
          background: var(--pam-teal);
          box-shadow: 0 6px 16px rgba(4,53,72,.25);
        }

        /* File uploader */
        [data-testid="stFileUploader"] section div{
          border: 1px dashed var(--pam-border) !important;
          border-radius: 14px !important;
          background: #fff;
        }

        /* Buttons — neutral base, brand on hover/active */
        .stButton>button{
          border-radius: 12px !important;
          padding: .7rem 1.1rem !important;
          border: 1px solid var(--pam-border) !important;
          background: #fff !important;
          color: var(--pam-teal) !important;         /* text in teal */
          font-weight: 700 !important;
          box-shadow: 0 6px 18px rgba(8,24,32,.06) !important;
          transition: all .18s ease;
        }
        .stButton>button:hover{
          background: var(--pam-teal) !important;
          color: #fff !important;
          transform: translateY(-1px);
        }
        .stButton>button:active{
          background: var(--pam-orange) !important;
          color: #fff !important;
          transform: translateY(0);
          box-shadow: 0 6px 16px rgba(237,66,36,.28) !important; /* orange glow */
        }

        /* Download button: outline teal */
        .stDownloadButton>button{
          border-radius: 12px !important;
          border: 1px solid var(--pam-teal) !important;
          background:#fff !important;
          color: var(--pam-teal) !important;
          font-weight:700 !important;
          box-shadow: 0 6px 16px rgba(8,24,32,.06) !important;
        }
        .stDownloadButton>button:hover{
          background: var(--pam-teal) !important; color:#fff !important;
        }

        /* Tabs */
        .stTabs [data-baseweb="tab-list"]{
          gap: 10px; border-bottom: 1px solid #e5e7eb; padding-top: 2px;
        }
        .stTabs [data-baseweb="tab"]{
          background: #fff;
          border: 1px solid #e5e7eb; border-bottom: none;
          border-top-left-radius: 14px; border-top-right-radius: 14px;
          padding: 10px 16px; font-weight: 700; color: #374151;
          box-shadow: 0 8px 20px rgba(8,24,32,.06);
          transition: transform .15s ease, box-shadow .15s ease, color .15s ease;
        }
        .stTabs [data-baseweb="tab"]:hover { transform: translateY(-2px); color: var(--pam-navy); }
        .stTabs [aria-selected="true"]{
          background: var(--pam-teal); color:#fff !important; border-color: transparent;
          box-shadow: 0 14px 28px rgba(4,53,72,.25);
        }

        /* Cards */
        .card{
          background:#fff; border-radius:16px; padding:18px;
          border:1px solid var(--pam-border);
          box-shadow: var(--pam-shadow);
          margin-bottom:16px;
        }
        .card h3{ margin-top:0; font-weight:700; font-size:18px; color: var(--pam-navy); }

        /* KPI mini cards */
        .kpi{
          background:#ffffff; border-radius:14px; padding:14px 16px;
          border:1px solid var(--pam-border);
          box-shadow: 0 10px 24px rgba(8,24,32,.05);
          display:flex; flex-direction:column; gap:6px; min-height:88px;
        }
        .kpi .value{ font-weight:800 !important; font-size:24px; color:var(--pam-navy); letter-spacing:-.3px; }
        .kpi .label{ font-size:12px; color:var(--pam-muted); }
        .kpi.ok{ border-inline-start:4px solid #16A34A; }     /* green */
        .kpi.warn{ border-inline-start:4px solid #F59E0B; }   /* amber */
        .kpi.danger{ border-inline-start:4px solid var(--pam-orange); }

        /* Badges & Pills */
        .badge{ display:inline-block; padding:.28rem .66rem; border-radius:999px; color:#fff; font-size:.82rem; margin-left:.4rem; }
        .crit{ background: var(--pam-orange); }
        .maj{ background: #F59E0B; }
        .min{ background: #9CA3AF; }
        .pill{ display:inline-block; padding:.28rem .66rem; border-radius:999px; background:#e6f2f7; color:var(--pam-teal); font-size:.82rem; margin:.2rem .3rem 0 0; border:1px solid #cfe3ea;}

        /* Responsive Tables inside .card */
        .card .table-wrap{ overflow-x:auto; -webkit-overflow-scrolling:touch; width:100%; }
        .card .table-wrap table{ width:100%; border-collapse:separate; border-spacing:0; }
        .card .table-wrap th, .card .table-wrap td{ white-space:nowrap; padding:.55rem .7rem; }
        .card .table-wrap thead th{ background:#edf2f7; font-weight:700; }
        .card .table-wrap tbody tr:nth-child(odd){ background:#fafafa; }

        /* Divider */
        .divider{ height:1px; width:100%; background:linear-gradient(90deg,transparent,#e9edf4,transparent); margin:8px 0 12px; }

        /* Tooltips */
        [data-baseweb="tooltip"]{
          max-width: 480px; background: #111827 !important; color:#fff !important;
          border-radius: 10px !important; padding: 10px 12px !important; font-size: .9rem !important;
          box-shadow: 0 12px 28px rgba(17,24,39,.25) !important; border: none !important;
        }

        /* Plotly tick font */
        .js-plotly-plot .xtick text, .js-plotly-plot .ytick text{
          font-family: "Vazirmatn",sans-serif !important; font-size:12px !important;
        }
        .js-plotly-plot .plotly .main-svg{ direction: ltr !important; }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ---------- Small helpers you already use ----------
def hero(title: str, subtitle: str = "", actions_html: str = None):
    """Simple hero bar using PAMCo palette (no heavy gradients)."""
    sub = f"<p style='margin:0;opacity:.95'>{subtitle}</p>" if (subtitle and subtitle.strip()) else ""
    actions = f"<div style='margin-top:10px'>{actions_html}</div>" if actions_html else ""
    st.markdown(
        f"""
        <div style="
            background: linear-gradient(120deg, var(--pam-teal), #0a2a39);
            color:#fff; border-radius:18px; padding:22px 20px; margin-bottom:16px;
            box-shadow: 0 18px 40px rgba(4,53,72,.22);
        "><h1 style="margin:0 0 6px 0; font-size:28px; font-weight:800; letter-spacing:.2px;">
            {title}
        </h1>{sub}{actions}</div>
        """,
        unsafe_allow_html=True,
    )


def card(title: str, body_html: str):
    """Primary card with title and arbitrary HTML body."""
    st.markdown(f"""<div class="card"><h3>{title}</h3>{body_html}</div>""", unsafe_allow_html=True)


def severity_badge(sev: str) -> str:
    """Return HTML badge for severity CRITICAL/MAJOR/MINOR."""
    s = (sev or "").upper()
    if s == "CRITICAL":
        cls, label = "crit", "CRITICAL"
    elif s == "MAJOR":
        cls, label = "maj", "MAJOR"
    else:
        cls, label = "min", "MINOR"
    return f'<span class="badge {cls}">{label}</span>'


def kpi(label: str, value: str, tone: str = "ok"):
    """Small KPI card with tone: ok | warn | danger"""
    tone = (tone or "ok").lower()
    tone_cls = "ok" if tone not in ("ok", "warn", "danger") else tone
    st.markdown(
        f"""
        <div class="kpi {tone_cls}">
          <div class="value">{value}</div>
          <div class="label">{label}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def divider():
    """Subtle divider line to separate sections."""
    st.markdown("""<div class="divider"></div>""", unsafe_allow_html=True)
# --- Backward-compatibility aliases (so old imports keep working) ---
def inject_rtl_and_theme():
    # old name -> new implementation
    return inject_pamco_theme()

def div():
    # old name -> new implementation
    return divider()
