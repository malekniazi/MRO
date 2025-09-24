# -*- coding: utf-8 -*-
from __future__ import annotations

# --- Auth imports first
from auth import login_block, logout_button, current_user, admin_user_panel

import math, os, io, re, json
import pandas as pd, numpy as np, streamlit as st
import plotly.graph_objects as go

from core_calcs import CalcParams, calc_all, pert_mean, pert_std
from qa_rules import run_qa_for_item, DEFAULT_THRESHOLDS, FEATURE_FLAGS_DEFAULT
from batch_io import read_inputs_xlsx
from ui_components import inject_rtl_and_theme, hero, card, severity_badge, kpi, divider

# ====================== THEME & TABS ======================
inject_rtl_and_theme()

# ---- احراز هویت قبل از UI اصلی ----
user = current_user()
if not user:
    hero("دستیار مدیریت کالا و قطعات یدکی PAMCo")
    login_block("ورود به سامانه")
    st.stop()  # مانع نمایش بقیه اپ تا وقتی وارد نشده

# پس از ورود:
hero("دستیار مدیریت کالا و قطعات یدکی PAMCo")
logout_button()

# --- ساخت داینامیک تب‌ها: اگر ادمین باشد، تب «مدیریت کاربران» اضافه می‌شود.
tab_names = ["🎯 کالا به کالا", "📊 اکسل یکجا", "🚨 نوت‌های مشکوک (QA)", "⚙️ تنظیمات QA", "📘 راهنما"]
is_admin = (user or {}).get("role", "user") == "admin"
if is_admin:
    tab_names.append("👤 مدیریت کاربران")

_tabs = st.tabs(tab_names)
if is_admin:
    tab_single, tab_batch, tab_qa, tab_settings, tab_help, tab_admin = _tabs
else:
    tab_single, tab_batch, tab_qa, tab_settings, tab_help = _tabs

# ====================== SESSION ======================
ss = st.session_state
ss.setdefault("uploaded_inputs_df", None)
ss.setdefault("uploaded_hist_df", None)
ss.setdefault("uploaded_prices_df", None)
ss.setdefault("qa_thresholds", dict(DEFAULT_THRESHOLDS))
ss.setdefault("qa_feature_flags", dict(FEATURE_FLAGS_DEFAULT))
ss.setdefault("template_bytes", None)
ss.setdefault("batch_export_bytes", None)

# ====================== LABELS & HELP ======================
QA_LABELS = {
    "cv_flat_ts":"ثبات مصرف مشکوک",
    "jump_multiplier":"جهش غیرعادی مصرف",
    "month_share_spike":"تجمع مصرف در یک‌ماه",
    "z_outlier":"آستانه پرت (Z)",
    "gap_p95_months":"فاصله‌های بدون مصرف",
    "annual_month_delta_abs":"اختلاف مطلق سال/ماه",
    "annual_month_delta_rel":"اختلاف نسبی سال/ماه",
    "price_vs_order_ratio":"نسبت قیمت/هزینه سفارش",
    "eoq_gt_D_multiplier":"EOQ نسبت به سالانه",
    "eoq_high_multiplier":"EOQ بسیار بزرگ",
    "max_i":"سقف نرخ نگهداری i",
    "min_i_suspect":"کف مشکوک i",
    "lt_std_vs_mean":"نوسان LT به میانگین",
    "lt_samples_min":"حداقل نمونه‌های LT",
    "lt_zero_std_n":"LT با σ≈۰ (نمونه زیاد)",
    "max_ratio_max_to_D":"Max نسبت به D",
    "rop_vs_meanlt_multiplier":"ROP نسبت به D×LT",
    "eoq_vs_rop_fraction":"EOQ نسبت به ROP",
    "lambda_poisson_switch":"سوئیچ به پواسون",
    "annual_cv_high":"CV سالانه بالا",
    "annual_jump_multiplier":"جهش سالانه",
    "annual_zero_years_for_spike":"سال‌های صفر قبل جهش",
    "annual_trend_slope_min":"آستانه شیبِ روند",
}
QA_DESCRIPTIONS = {
    "cv_flat_ts": "ضریب تغییرات مصرف ماه‌ها. CV = σ/میانگین. خیلی کم → داده یکنواخت/ثبت غیرواقعی.",
    "jump_multiplier": "نسبت مصرف سال اخیر به میانه سال‌های قبل. بزرگ بودن → جهش غیرعادی.",
    "month_share_spike": "سهم بزرگ‌ترین ماه از کل سال. خیلی زیاد → ثبت یک‌جای حواله/فاکتور.",
    "z_outlier": "آستانه |Z| پرت‌های ماهانه؛ Z=(x-میانگین)/σ. معمولاً 3 مناسب است.",
    "gap_p95_months": "صدک 95 فاصله‌های بدون مصرف؛ بزرگ بودن → آیتم کم‌مصرف/داده ناقص.",
    "annual_month_delta_abs": "اختلاف مطلق سالانه ثبت‌شده با جمع ماه‌ها؛ زیاد بودن = ناسازگاری.",
    "annual_month_delta_rel": "اختلاف نسبی (٪) بین سالانه و مجموع ماه‌ها.",
    "price_vs_order_ratio": "C/A؛ غیرعادی بودن یعنی A یا C اشتباه و EOQ تحت تاثیر.",
    "eoq_gt_D_multiplier": "EOQ نسبت به D؛ EOQ نباید از D بزرگ‌تر شود.",
    "eoq_high_multiplier": "EOQ بسیار بزرگ → خواب سرمایه؛ A یا i را بررسی کنید.",
    "max_i": "سقف منطقی i (سرمایه+انبار+کهنگی). بالاتر از حدود 50٪ معمولاً غیرواقعی.",
    "min_i_suspect": "i خیلی پایین (مثلاً <2٪) غیرواقعی است.",
    "lt_std_vs_mean": "σ_LT / LT̄؛ بزرگ بودن → عدم‌قطعیت بالا.",
    "lt_samples_min": "حداقل n نمونه برای برآورد قابل‌اعتماد σ_LT.",
    "lt_zero_std_n": "n زیاد اما σ≈۰ → احتمال ثبت‌های ثابت/کپی. این وضعیت طبیعی نیست.",
    "max_ratio_max_to_D": "نسبت Max به D؛ بزرگ بودن → انبار بیش از حد.",
    "rop_vs_meanlt_multiplier": "ROP به D×LT̄؛ بزرگ بودن → SS زیاد/پارامتر اشتباه.",
    "eoq_vs_rop_fraction": "EOQ به ROP؛ خیلی کوچک → A یا i/C اشتباه.",
    "lambda_poisson_switch": "λ=D×LT̄؛ اگر کوچک، مدل پواسون بهتر از نرمال.",
    "annual_cv_high": "CV مصرف سالانه بالا → نوسان شدید.",
    "annual_jump_multiplier": "جهش سالانه نسبت به سال‌های قبل.",
    "annual_zero_years_for_spike": "سال‌های صفر پشت‌سرهم سپس جهش بزرگ.",
    "annual_trend_slope_min": "حداقل شیب روند سالانه برای هشدار.",
}
QA_FLAG_LABELS = {
    "SV02_check_service_z_consistency": "همخوانی سرویس و Z",
    "EC06_low_carry_rate": "هشدار i غیرعادی پایین",
    "LT03_min_samples": "الزام حداقل نمونه LT",
    "LT04_zero_std_many_samples": "هشدار σ≈۰ با نمونه زیاد",
    "INV_health_checks": "سلامت موجودی (کمبود/مازاد)",
    "AN03_trend_check": "بررسی روند سالانه",
}
QA_FLAG_DESCRIPTIONS = {
    "SV02_check_service_z_consistency":
        "Z باید با سطح سرویس سازگار باشد (Z↔Service). اختلاف معنی‌دار → تنظیمات ناسازگار.",
    "EC06_low_carry_rate":
        "اگر i (نرخ نگهداری سالانه) از حداقل منطقی کمتر باشد، فلگ می‌زند. i≈سرمایه+انبار+ریسک.",
    "LT03_min_samples":
        "اگر n نمونه‌های LT کمتر از حداقل باشد، σ_LT قابل اتکا نیست → هشدار.",
    "LT04_zero_std_many_samples":
        "n زیاد اما σ_LT≈۰ → احتمال ثبت‌های ثابت/کپی. این وضعیت طبیعی نیست.",
    "INV_health_checks":
        "دو چک: ۱) کمبود شدید (on_hand ≪ ROP) ۲) مازاد شدید (on_hand ≫ Max). حدها از آستانه‌ها خوانده می‌شود.",
    "AN03_trend_check":
        "با رگرسیون ساده روی سال‌ها، شیب روند را می‌سنجد. |شیب|>آستانه → روند واضح.",
}

QA_GROUPS = {
    "سری زمانی": [
        "cv_flat_ts","jump_multiplier","month_share_spike","z_outlier","gap_p95_months"
    ],
    "سازگاری سالانه/ماهانه": [
        "annual_month_delta_abs","annual_month_delta_rel"
    ],
    "اقتصادی/مالی": [
        "price_vs_order_ratio","eoq_gt_D_multiplier","eoq_high_multiplier","max_i","min_i_suspect"
    ],
    "لیدتایم": [
        "lt_std_vs_mean","lt_samples_min","lt_zero_std_n"
    ],
    "نتایج": [
        "max_ratio_max_to_D","rop_vs_meanlt_multiplier","eoq_vs_rop_fraction"
    ],
    "انتخاب مدل": [
        "lambda_poisson_switch"
    ],
    "سالانه (بدون ماهانه)": [
        "annual_cv_high","annual_jump_multiplier","annual_zero_years_for_spike","annual_trend_slope_min"
    ],
}

# ====================== HELPERS ======================
def _to_float(x, default=0.0):
    try:
        if x is None or (isinstance(x, str) and x.strip() == ""):
            return default
        return float(str(x).replace(",", "").strip())
    except:
        return default

def _parse_csv_numbers(s: str) -> list[float]:
    if s is None: return []
    try:
        parts = [p.strip() for p in str(s).split(",")]
        return [float(p) for p in parts if p != ""]
    except:
        return []

def _derive_D_from_row(row) -> tuple[float, float]:
    dem_mode = str(row.get("dem_mode") or "").strip().lower()
    if dem_mode == "years":
        vals = _parse_csv_numbers(row.get("dem_years"))
        if len(vals) == 1: return float(vals[0]), 0.0
        if len(vals) > 1:
            s = pd.Series(vals)
            return float(s.mean()), float(s.std(ddof=1))
    elif dem_mode in ("expert", "pert"):
        a = _to_float(row.get("dem_a"), 0.0)
        m = _to_float(row.get("dem_m"), 0.0)
        b = _to_float(row.get("dem_b"), 0.0)
        if any([a, m, b]):
            return float(pert_mean(a, m, b)), float(pert_std(a, b))
    return 0.0, 0.0

def _derive_LT_from_row(row) -> tuple[float, float]:
    lt_mode = str(row.get("lt_mode") or "").strip().lower()
    lt_unit = str(row.get("lt_unit") or "years").strip().lower()
    to_years = (lambda x: x/12.0) if lt_unit in ("months", "month", "ماه") else (lambda x: x)
    if lt_mode.startswith("samples"):
        samples = _parse_csv_numbers(row.get("lt_samples"))
        if len(samples) == 1:
            return float(to_years(samples[0])), 0.0
        if len(samples) > 1:
            s = pd.Series([to_years(v) for v in samples])
            return float(s.mean()), float(s.std(ddof=1))
    elif lt_mode in ("expert", "pert"):
        a = to_years(_to_float(row.get("lt_a"), 0.0))
        m = to_years(_to_float(row.get("lt_m"), 0.0))
        b = to_years(_to_float(row.get("lt_b"), 0.0))
        if any([a, m, b]):
            return float(pert_mean(a, m, b)), float(pert_std(a, b))
    return 0.0, 0.0

def parse_service_or_z(service_str: str, z_str: str):
    s = None; z = None
    try:
        if service_str:
            txt = service_str.strip().replace("%", "")
            val = float(txt)
            if val > 1.0: val = val / 100.0
            if 0.0 < val < 1.0: s = val
    except: s = None
    try:
        if z_str:
            z = float(z_str)
            if z < 0: z = None
    except: z = None
    return s, z

def _status_tone(rop_gap_signed: float, max_surplus_signed: float) -> str:
    if rop_gap_signed < 0: return "danger"
    if max_surplus_signed > 0: return "warn"
    return "ok"

def _clean_floats(values:list[float]) -> list[float]:
    out=[]
    for v in values:
        try:
            if v is None: continue
            f=float(v)
            if np.isnan(f): continue
            out.append(f)
        except: continue
    return out

def _qa_args():
    return ss["qa_thresholds"], ss["qa_feature_flags"]

def _template_excel_bytes() -> bytes:
    path = "templates/inventory_inputs_template.xlsx"
    if os.path.exists(path):
        with open(path, "rb") as f: return f.read()
    from io import BytesIO
    from openpyxl import Workbook
    from openpyxl.utils import get_column_letter
    os.makedirs("templates", exist_ok=True)
    wb = Workbook()
    ws = wb.active; ws.title = "Inputs"
    headers = [
        "item_code","item_desc","method",
        "dem_mode","dem_years","dem_a","dem_m","dem_b",
        "lt_mode","lt_unit","lt_samples","lt_a","lt_m","lt_b",
        "service_level","Z","A","C","i","on_hand"
    ]
    ws.append(headers)
    ws.append(["V-1001","Valve 2-inch","normal","years","120,100,140","","","",
               "samples","months","2,3,4","","","",0.95,"",500.0,100.0,0.14,80])
    for c in range(1, len(headers)+1):
        ws.column_dimensions[get_column_letter(c)].width = 18
    wb.create_sheet("History").append(["item_code","period","demand"])
    wb.create_sheet("Prices").append(["item_code","period","price"])
    buf = BytesIO(); wb.save(buf); data = buf.getvalue(); buf.close()
    with open(path, "wb") as f: f.write(data)
    return data

# --------- Friendly currency inputs ---------
_PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٫٬", "0123456789..")
def _parse_human_number(s: str, default=0.0) -> float:
    try:
        if s is None: return default
        s = str(s).strip().translate(_PERSIAN_DIGITS)
        s = s.replace(",", "")
        m = re.findall(r"-?\d+(?:\.\d+)?", s)
        return float(m[0]) if m else default
    except:
        return default

def comma_number_input(label: str, value: float, key: str, help: str = None, decimals: int = 2) -> float:
    fmt = f"{{:,.{decimals}f}}"
    if key not in ss:
        ss[key] = fmt.format(float(value))
    def _fmt_cb():
        raw = ss.get(key, "")
        val = _parse_human_number(raw, value)
        ss[key] = fmt.format(val)
    st.text_input(label, key=key, help=help, on_change=_fmt_cb)
    return round(_parse_human_number(ss.get(key, value), value), decimals)

# ====================== TAB: SINGLE ======================
with tab_single:
    card("تنظیمات آیتم", "<p>ورودی‌ها را تکمیل کنید؛ خلاصهٔ میانگین و انحراف معیار زیر هر بخش نمایش داده می‌شود.</p>")

    c0, c1, c2, c3 = st.columns([1.6,1,1,1])
    item_code = c0.text_input("کُد/شرح کالا", placeholder="مثلاً: Valve 2-inch",
                              help="هر شناسه‌ای برای شناسایی کالا.")
    method = c1.selectbox("روش محاسبه", ["normal (پرمصرف)", "poisson (کم‌مصرف)"], index=0,
                          help="برای مصرف‌های کم‌رخداد، پواسون مناسب‌تر است.").split(" ")[0]
    service_percent_text = c2.text_input(
        "سطح سرویس (%)", value="95",
        help="سازمان‌های حساس می‌توانند تا 99.999% بروند؛ معمولی‌ها حدود 95%."
    )
    z_str = c3.text_input("Z (اختیاری - Override)", value="", help="اگر خالی باشد از سطح سرویس محاسبه می‌شود.")
    service, z_override = parse_service_or_z(service_percent_text, z_str)

    # -------- Demand --------
    st.markdown("### مصرف سالانه (D)")
    dem_mode = st.radio("روش ورود مصرف", ["years (چند سال)", "expert (سه‌نقطه خبره)"], horizontal=True, key="dem_mode_single",
                        help="یا چند سال عدد بدهید، یا سه نقطهٔ PERT (کمینه/محتمل/بیشینه).")
    vals_years = None
    if dem_mode.startswith("years"):
        years_count = st.number_input("تعداد سال‌های قابل ورود", min_value=1, max_value=20, value=12, step=1)
        cols = st.columns(6); year_vals = []
        for i in range(int(years_count)):
            c = cols[i % 6]
            year_vals.append(c.number_input(f"سال {i+1}", min_value=0.0, value=0.0, step=1.0, format="%.2f", key=f"dem_year_{i}"))
        vals = _clean_floats(year_vals); vals_years = vals if len(vals)>0 else None
        if len(vals)>1:
            D=float(pd.Series(vals).mean()); D_std=float(pd.Series(vals).std(ddof=1))
        elif len(vals)==1:
            D=float(vals[0]); D_std=0.0
        else:
            D=0.0; D_std=0.0
        card("خلاصه مصرف", f"<div class='pill'>D̄ = {D:.2f}</div> <div class='pill'>σD = {D_std:.2f}</div>")
    else:
        a1,a2,a3=st.columns(3)
        dem_b=a1.number_input("مصرف بیشینه (بدبینانه) b", min_value=0.0, value=160.0, step=1.0, format="%.2f")
        dem_m=a2.number_input("مصرف محتمل m",   min_value=0.0, value=120.0, step=1.0, format="%.2f")
        dem_a=a3.number_input("مصرف کمینه (خوش‌بینانه) a", min_value=0.0, value=80.0, step=1.0, format="%.2f")
        D=pert_mean(dem_a,dem_m,dem_b); D_std=pert_std(dem_a,dem_b)
        card("خلاصه مصرف (PERT)", f"<div class='pill'>D̄ = {D:.2f}</div> <div class='pill'>σD = {D_std:.2f}</div>")

    # -------- Lead Time --------
    st.markdown("### Lead Time")
    lt_unit = st.radio("واحد لیدتایم", ["ماه", "سال"], horizontal=True, key="lt_unit_single")
    to_years = (lambda x: x/12.0) if lt_unit == "ماه" else (lambda x: x)
    lt_mode = st.radio("روش ورود Lead Time", ["samples (هر تعداد)", "expert (سه‌نقطه خبره)"], horizontal=True, key="lt_mode_single")
    if lt_mode.startswith("samples"):
        n_samples = st.number_input(f"تعداد نمونه‌های LT ({lt_unit})", min_value=1, max_value=36, value=12, step=1, key="lt_n_samples")
        cols = st.columns(6); lt_vals_raw = []
        for i in range(int(n_samples)):
            c = cols[i % 6]
            lt_vals_raw.append(c.number_input(f"نمونه {i+1}", min_value=0.0, value=0.0, step=0.1, format="%.2f", key=f"lt_s_{i}"))
        lt_vals_years = [to_years(v) for v in _clean_floats(lt_vals_raw)]
        if len(lt_vals_years)>1:
            LT_mean=float(pd.Series(lt_vals_years).mean()); LT_std=float(pd.Series(lt_vals_years).std(ddof=1))
        elif len(lt_vals_years)==1:
            LT_mean=float(lt_vals_years[0]); LT_std=0.0
        else:
            LT_mean=0.0; LT_std=0.0
        card("خلاصه Lead Time", f"<div class='pill'>LT̄ = {LT_mean:.2f} سال</div> <div class='pill'>σLT = {LT_std:.2f} سال</div>")
    else:
        b1,b2,b3=st.columns(3); fmt="%.2f"; lbl="(ماه)" if lt_unit=="ماه" else "(سال)"
        lt_b=b1.number_input(f"LT بیشینه (بدبینانه) b {lbl}", min_value=0.0, value=4.0 if lt_unit=="ماه" else 0.35, step=0.1, format=fmt)
        lt_m=b2.number_input(f"LT محتمل m {lbl}",   min_value=0.0, value=3.0 if lt_unit=="ماه" else 0.25, step=0.1, format=fmt)
        lt_a=b3.number_input(f"LT کمینه (خوش‌بینانه) a {lbl}", min_value=0.0, value=2.0 if lt_unit=="ماه" else 0.2,  step=0.1, format=fmt)
        lt_a_y, lt_m_y, lt_b_y = to_years(lt_a), to_years(lt_m), to_years(lt_b)
        LT_mean=pert_mean(lt_a_y,lt_m_y,lt_b_y); LT_std=pert_std(lt_a_y,lt_b_y)
        card("خلاصه Lead Time (PERT)", f"<div class='pill'>LT̄ = {LT_mean:.2f} سال</div> <div class='pill'>σLT = {LT_std:.2f} سال</div>")

    # -------- Costs --------
    st.markdown("### هزینه‌ها و موجودی")
    cA,cC,ci,co=st.columns(4)
    A = comma_number_input("هزینه هر سفارش A (تومان)", 500.0, "money_A",
                           help="هزینه ثابت راه‌اندازی سفارش: اداری/بازرگانی/حمل ثابت و…")
    C = comma_number_input("قیمت واحد C (تومان)", 100.0, "money_C", help="قیمت خرید هر قطعه (قیمت امروز).")
    i=ci.number_input("نرخ سالانه نگهداری i", min_value=0.0, value=0.14, step=0.01, format="%.2f")
    on_hand=co.number_input("موجودی فعلی", min_value=0.0, value=0.0, step=1.0, format="%.2f")

    monthly_csv = st.text_area("اختیاری: تاریخچه ماهانه (برای QA) — مقادیر را با کاما جدا کنید",
                               placeholder="مثلاً: 0,0,1,0,2,...")

    if st.button("محاسبه"):
        params=CalcParams(
            method=method,
            D_annual=D, D_std=(D_std or None),
            LT_mean=LT_mean, LT_std=(LT_std or None),
            A=A, C=C, i=i, on_hand=on_hand,
            service_level=service, z=z_override
        )
        res=calc_all(params)

        ROPi = int(math.ceil(res["ROP"]))
        EOQi = int(math.ceil(res["EOQ"]))
        Max_app = ROPi + EOQi

        gap_vs_ROP_signed     = res["on_hand"] - ROPi
        surplus_vs_Max_signed = res["on_hand"] - Max_app

        shortage_qty = max(ROPi - res["on_hand"], 0)
        surplus_qty  = max(res["on_hand"] - Max_app, 0)
        value_shortage = -shortage_qty * C
        value_surplus  =  surplus_qty  * C

        c1, c2, c3, c4 = st.columns(4)
        with c1: kpi("وضعیت", res["status"], _status_tone(gap_vs_ROP_signed, surplus_vs_Max_signed))
        with c2: kpi("Min/ROP", f"{ROPi}")
        with c3: kpi("Max (ROP+EOQ)", f"{Max_app}")
        with c4: kpi("EOQ", f"{EOQi}")
        divider()

        gauge_limit = max(Max_app * 1.25, res["on_hand"] * 1.2, ROPi * 1.5, 1.0)
        fig_g = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=float(res["on_hand"]),
            number={'font': {'size': 26}},
            delta={'reference': ROPi, 'increasing': {'color': '#10B981'}, 'decreasing': {'color': '#EF4444'}},
            title={'text': "📟 موجودی فعلی", 'font': {'size': 16}},
            gauge={
                'shape': "angular",
                'axis': {'range': [0, gauge_limit]},
                'bar': {'color': '#7C3AED'},
                'bgcolor': 'white',
                'borderwidth': 0,
                'steps': [
                    {'range': [0, ROPi],              'color': '#fee2e2'},
                    {'range': [ROPi, Max_app],        'color': '#dcfce7'},
                    {'range': [Max_app, gauge_limit], 'color': '#fef3c7'}
                ],
                'threshold': {'line': {'color': '#f59e0b', 'width': 3}, 'thickness': 0.8, 'value': Max_app}
            }
        ))
        fig_g.update_layout(template="plotly_white", margin=dict(l=20, r=20, t=10, b=0), height=320)
        st.plotly_chart(fig_g, use_container_width=True)

        df_out=pd.DataFrame([{
            "item_code": item_code or "-",
            "Z": res["Z"], "D": res["D"], "LT": res["LT"],
            "SS": res["SS"], "ROP": ROPi, "EOQ": EOQi,
            "Min": ROPi, "Max": Max_app, "on_hand": res["on_hand"],
            "gap_vs_ROP_signed": gap_vs_ROP_signed,
            "surplus_vs_Max_signed": surplus_vs_Max_signed,
            "shortage_qty": shortage_qty, "value_shortage": value_shortage,
            "surplus_qty": surplus_qty,   "value_surplus": value_surplus,
            "status": res["status"]
        }])
        for col in df_out.select_dtypes(include=[np.number]).columns:
            if col in ["ROP","EOQ","Min","Max"]: df_out[col] = df_out[col].astype(int)
            else: df_out[col] = df_out[col].round(2)
        card("نتایج عددی", f"<div class='table-wrap'>{df_out.to_html(index=False, border=0)}</div>")

        bars = pd.DataFrame({
            "شاخص": ["موجودی", "Min (ROP)", "Max (ROP+EOQ)", "EOQ"],
            "مقدار": [res["on_hand"], ROPi, Max_app, EOQi]
        })
        bar = go.Bar(x=bars["شاخص"], y=bars["مقدار"], text=bars["مقدار"], textposition="auto")
        fig_bar = go.Figure(data=[bar])
        fig_bar.update_layout(
            template="plotly_white", margin=dict(l=90, r=24, t=10, b=48),
            bargap=0.25, xaxis_title=None, yaxis_title=None,
            yaxis=dict(automargin=True, tickfont=dict(size=12)),
            xaxis=dict(tickfont=dict(size=12)), height=340
        )
        st.plotly_chart(fig_bar, use_container_width=True)

        monthly_series=None
        if monthly_csv and monthly_csv.strip():
            try:
                mvals=[float(x.strip()) for x in monthly_csv.split(",")]
                periods=pd.period_range(start="2020-01", periods=len(mvals), freq="M").astype(str)
                monthly_series=pd.Series(mvals, index=pd.Index(periods, name="period"), name="demand")
            except Exception as e:
                st.warning(f"قادر به خواندن تاریخچه ماهانه نیست: {e}")

        annual_list = vals_years if dem_mode.startswith("years") else None
        thr, feats = _qa_args()
        res_for_qa = dict(res)
        res_for_qa.update({
            "ROP": ROPi, "EOQ": EOQi, "Min": ROPi, "Max": float(Max_app),
            "surplus_vs_Max": float(surplus_vs_Max_signed), "gap_vs_ROP": float(gap_vs_ROP_signed)
        })

        flags=run_qa_for_item(
            item_code=item_code or "-",
            inputs_row={
                "D_annual": res["D"], "LT_mean": res["LT"],
                "LT_std": (res.get("LT_std") or None),
                "A": A, "C": C, "i": i, "method": method,
                "service_level": service, "annual_list": annual_list,
            },
            results_row=res_for_qa, monthly_history=monthly_series, price_history=None,
            thresholds=thr, feature_flags=feats
        )
        card("یادداشت‌های کیفیت داده (QA)",
             "<br/>".join(f"{severity_badge(f.severity)} <b>{f.rule_id}</b> — {f.reason}" for f in flags) if flags
             else "<span class='pill'>موردی یافت نشد.</span>")

# ====================== TAB: BATCH ======================
with tab_batch:
    card("ورود اکسل", """
    این بخش فایل اکسل <b>ورودی</b> را می‌خواند و محاسبات را انجام می‌دهد.<br/>
    <b>Sheet ضروری:</b> Inputs — <b>Sheet‌های اختیاری:</b> History، Prices.<br/>
    پس از محاسبه، می‌توانید اکسل نتایج را دانلود کنید که ستون‌های خروجی به شیت Inputs افزوده شده است.
    """)

    col_dl, _ = st.columns([1,3])
    with col_dl:
        st.button("📥 آماده‌سازی تمپلیت اکسل", type="primary",
                  help="برای دریافت فایل نمونه استاندارد کلیک کنید.",
                  on_click=lambda: ss.update(template_bytes=_template_excel_bytes()))
    if ss.get("template_bytes"):
        st.download_button("دانلود فایل تمپلیت (inventory_inputs_template.xlsx)",
                           data=ss["template_bytes"],
                           file_name="inventory_inputs_template.xlsx",
                           type="secondary")

    uploaded = st.file_uploader("انتخاب فایل اکسل", type=["xlsx"])
    if uploaded is not None:
        try:
            inputs_df, hist_df, prices_df = read_inputs_xlsx(uploaded)
            ss["uploaded_inputs_df"]=inputs_df
            ss["uploaded_hist_df"]=hist_df
            ss["uploaded_prices_df"]=prices_df
            card("پیش‌نمایش Inputs", f"<div class='table-wrap'>{inputs_df.head(7).to_html(index=False, border=0)}</div>")
            if hist_df is not None:
                card("پیش‌نمایش History", f"<div class='table-wrap'>{hist_df.head(7).to_html(index=False, border=0)}</div>")
        except Exception as e:
            st.error(f"خطا در خواندن فایل: {e}")

    if ss["uploaded_inputs_df"] is not None and st.button("محاسبه Batch"):
        inputs_df=ss["uploaded_inputs_df"].copy()
        hist_df=ss["uploaded_hist_df"]; prices_df=ss["uploaded_prices_df"]

        hist_groups = {k: g.set_index("period")["demand"] for k,g in hist_df.groupby("item_code")} \
            if (hist_df is not None and all(c in hist_df.columns for c in ["item_code","period","demand"])) else None
        price_groups = {k: g.set_index("period")["price"] for k,g in prices_df.groupby("item_code")} \
            if (prices_df is not None and all(c in prices_df.columns for c in ["item_code","period","price"])) else None

        thr, feats = _qa_args()
        results=[]; flags_all=[]

        for _, row in inputs_df.iterrows():
            item_code = str(row.get("item_code") or "").strip()
            method    = str(row.get("method") or "normal").strip().lower()

            D_calc   = _to_float(row.get("D_annual_calc"), None)
            Dstd_calc= _to_float(row.get("D_std_calc"), None)
            D_mean_der, D_std_der = _derive_D_from_row(row)
            D     = D_calc  if (D_calc  not in (None, 0.0)) else D_mean_der
            D_std = Dstd_calc if (Dstd_calc not in (None,)) else D_std_der

            LTm_calc= _to_float(row.get("LT_mean_calc"), None)
            LTs_calc= _to_float(row.get("LT_std_calc"), None)
            LTm_der, LTs_der = _derive_LT_from_row(row)
            LTm   = LTm_calc if (LTm_calc not in (None, 0.0)) else LTm_der
            LTs   = LTs_calc if (LTs_calc not in (None,)) else LTs_der

            A = _to_float(row.get("A"), 0.0)
            C = _to_float(row.get("C"), 0.0)
            i = _to_float(row.get("i"), 0.0)
            on_hand = _to_float(row.get("on_hand"), 0.0)

            service = row.get("service_level", None)
            service = _to_float(service, None) if service not in (None,"") else None
            if service is not None and service > 1.0: service = service/100.0
            z_val = row.get("Z", None)
            z_val = _to_float(z_val, None) if z_val not in (None,"") else None

            res=calc_all(CalcParams(
                method=method,
                D_annual=float(D or 0.0), D_std=(float(D_std) if D_std not in (None,0.0) else None),
                LT_mean=float(LTm or 0.0), LT_std=(float(LTs) if LTs not in (None,0.0) else None),
                A=A, C=C, i=i, on_hand=on_hand,
                service_level=service, z=z_val
            ))

            ROPi = int(math.ceil(res["ROP"]))
            EOQi = int(math.ceil(res["EOQ"]))
            Max_app = ROPi + EOQi

            gap_vs_ROP_signed     = res["on_hand"] - ROPi
            surplus_vs_Max_signed = res["on_hand"] - Max_app

            shortage_qty = max(ROPi - res["on_hand"], 0)
            surplus_qty  = max(res["on_hand"] - Max_app, 0)
            value_shortage = -shortage_qty * C
            value_surplus  =  surplus_qty  * C

            monthly_series = hist_groups.get(item_code) if hist_groups else None
            flags=run_qa_for_item(
                item_code=item_code,
                inputs_row={"D_annual": float(D or 0.0), "LT_mean": float(LTm or 0.0), "LT_std": (float(LTs) if LTs else None),
                            "A": A, "C": C, "i": i, "method": method, "service_level": service},
                results_row={
                    **res,
                    "ROP": ROPi, "EOQ": EOQi, "Min": ROPi, "Max": float(Max_app),
                    "surplus_vs_Max": float(surplus_vs_Max_signed), "gap_vs_ROP": float(gap_vs_ROP_signed)
                },
                monthly_history=monthly_series,
                price_history=price_groups.get(item_code) if price_groups else None,
                thresholds=thr, feature_flags=feats
            )

            note_texts = [f"[{f.severity}] {f.rule_id} — {f.reason}" for f in flags][:6]
            while len(note_texts) < 6:
                note_texts.append("")

            results.append({
                "item_code": item_code, "method": method, "Z": res["Z"],
                "D": res["D"], "LT": res["LT"], "SS": res["SS"],
                "ROP": ROPi, "EOQ": EOQi, "Min": ROPi, "Max": Max_app,
                "on_hand": round(res["on_hand"],2),
                "gap_vs_ROP_signed": round(gap_vs_ROP_signed,2),
                "surplus_vs_Max_signed": round(surplus_vs_Max_signed,2),
                "shortage_qty": round(shortage_qty,2), "value_shortage": round(value_shortage,2),
                "surplus_qty": round(surplus_qty,2),   "value_surplus": round(value_surplus,2),
                "qa_1": note_texts[0], "qa_2": note_texts[1], "qa_3": note_texts[2],
                "qa_4": note_texts[3], "qa_5": note_texts[4], "qa_6": note_texts[5],
                "status": res["status"]
            })
            flags_all.extend(flags)

        df_res = pd.DataFrame(results)
        card("نتایج Batch", f"<div class='table-wrap'>{df_res.to_html(index=False, border=0)}</div>")

        try:
            export_df = ss["uploaded_inputs_df"].copy()
            res_df    = df_res.copy()
            def _norm_key(series: pd.Series) -> pd.Series:
                return series.astype(str).str.strip()
            if "item_code" in export_df.columns and "item_code" in res_df.columns:
                export_df["item_code"] = _norm_key(export_df["item_code"])
                res_df["item_code"]    = _norm_key(res_df["item_code"])
                to_add = res_df.drop(columns=["item_code"]).add_prefix("res_")
                res_for_merge = pd.concat([res_df[["item_code"]], to_add], axis=1)
                merged = export_df.merge(res_for_merge, on="item_code", how="left")
            else:
                merged = export_df
            buf = io.BytesIO()
            with pd.ExcelWriter(buf, engine="openpyxl") as writer:
                merged.to_excel(writer, index=False, sheet_name="Inputs_With_Results")
                df_res.to_excel(writer, index=False, sheet_name="Results")
                if ss.get("uploaded_hist_df") is not None:
                    ss["uploaded_hist_df"].to_excel(writer, index=False, sheet_name="History")
                if ss.get("uploaded_prices_df") is not None:
                    ss["uploaded_prices_df"].to_excel(writer, index=False, sheet_name="Prices")
            ss["batch_export_bytes"] = buf.getvalue()
            buf.close()
        except Exception as e:
            st.error(f"خطا در ساخت فایل خروجی اکسل: {e}")
            ss["batch_export_bytes"] = None

        if ss.get("batch_export_bytes"):
            st.download_button(
                "⬇️ دانلود اکسل نتایج (Inputs_With_Results.xlsx)",
                data=ss["batch_export_bytes"],
                file_name="Inputs_With_Results.xlsx",
                type="primary"
            )

        card("یادداشت‌های QA (Batch)",
             "<br/>".join(f"{severity_badge(f.severity)} <b>{f.rule_id}</b> — [{f.item_code}] {f.reason}" for f in flags_all)
             if flags_all else "<span class='pill'>موردی یافت نشد.</span>")

# ====================== TAB: QA NOTES ======================
with tab_qa:
    card("راهنمای مشاهده نوت‌های QA", "<p>نتایج QA در همان تب‌های «کالا به کالا» و «اکسل یکجا» نمایش داده می‌شود.</p>")

# ====================== TAB: QA SETTINGS ======================
def _field_widget(label: str, key: str, value, help_text: str = None):
    try: v = float(value)
    except: v = 0.0
    is_int_like = abs(v - round(v)) < 1e-9
    if is_int_like:
        return st.number_input(label, value=int(round(v)), step=1, key=f"thr_{key}", help=help_text)
    return st.number_input(label, value=round(v, 2), step=0.01, format="%.2f",
                           key=f"thr_{key}", help=help_text)

def _reset_qa_settings():
    ss["qa_thresholds"] = dict(DEFAULT_THRESHOLDS)
    ss["qa_feature_flags"] = dict(FEATURE_FLAGS_DEFAULT)
    st.toast("تنظیمات QA به پیش‌فرض برگشت.", icon="✅")
    st.rerun()

with tab_settings:
    left, right = st.columns([3,1])
    with left:
        card("تنظیمات QA", "<p>آستانه‌ها و سوئیچ‌ها را ویرایش کنید. با جست‌وجو سریع‌تر فیلدها را پیدا کنید.</p>")
    with right:
        st.button("↩️ بازنشانی پیش‌فرض‌ها", type="secondary",
                  help="بازگرداندن همه آستانه‌ها و فلگ‌ها",
                  on_click=_reset_qa_settings)

    thr, feats = _qa_args()
    q = st.text_input("جست‌وجو در نام فیلدها (مثلاً: LT یا EOQ یا month)", value="").strip().lower()

    colA, colB = st.columns(2)
    for idx, (group_title, keys) in enumerate(QA_GROUPS.items()):
        visible_keys = [k for k in keys if (q in k.lower() or q == "")]
        if not visible_keys: continue
        target = colA if idx % 2 == 0 else colB
        with target:
            card(group_title, f"<div class='pill'>{group_title}</div>")
            cols = st.columns(3)
            for i, k in enumerate(visible_keys):
                with cols[i % 3]:
                    label = QA_LABELS.get(k, k)
                    current_val = thr.get(k, DEFAULT_THRESHOLDS.get(k, 0.0))
                    desc = QA_DESCRIPTIONS.get(k, "")
                    new_val = _field_widget(label, k, current_val, help_text=desc)
                    thr[k] = int(new_val) if isinstance(new_val, int) else round(float(new_val), 2)

    st.divider()
    st.markdown("#### Feature Flags")
    f1, f2 = st.columns(2)
    names = sorted(feats.keys()); half = (len(names) + 1) // 2
    for i, name in enumerate(names):
        tgt = f1 if i < half else f2
        with tgt:
            label = QA_FLAG_LABELS.get(name, name)
            help_txt = QA_FLAG_DESCRIPTIONS.get(name, "")
            feats[name] = st.toggle(label, value=bool(feats[name]), help=help_txt)

    ss["qa_thresholds"] = thr
    ss["qa_feature_flags"] = feats
    card("راهنما", "<ul><li>روی هر فیلد ماوس ببرید تا توضیح کوتاه نمایش داده شود.</li><li>↩️ همه مقادیر را به پیش‌فرض برمی‌گرداند.</li></ul>")

# ====================== TAB: HELP ======================
with tab_help:
    st.markdown("### راهنمای جامع سامانه")
    st.markdown("""
**کار سامانه چیست؟**  
با گرفتن مصرف سالانه (تاریخی یا PERT)، لیدتایم (نمونه‌ها یا PERT)، و پارامترهای هزینه‌ای (A, C, i)،
شاخص‌های موجودی **ROP/Min، Max، EOQ** را محاسبه می‌کند و با قوانین **QA** کیفیت داده و معقول‌بودن نتایج را بررسی می‌کند.

#### ورودی‌ها
- **D (مصرف سالانه)**: یا چند سال داده وارد کنید، یا روش **Expert/PERT** با سه نقطه:  
  - **کمینه (a)** بهترین‌حالت، **محتمل (m)** حالت معمول، **بیشینه (b)** بدترین‌حالت.  
  - فرمول‌های PERT:  **میانگین** = (a + 4m + b) / 6  ،  **σ تقریبی** = (b - a) / 6
- **Lead Time (LT)**: مانند بالا، با نمونه‌های واقعی یا PERT وارد می‌شود (خروجی بر حسب سال).
- **A**: هزینه‌ی ثابت هر سفارش (اداری/بازرگانی/حمل ثابت و…).  
- **C**: قیمت واحد کالا.  
- **i**: نرخ سالانه نگهداری (سرمایه + انبار + ریسک).  
- **Service/Z**: اگر Z را خالی بگذارید از سطح سرویس محاسبه می‌شود.
  - برای سازمان‌های حساس به توقف تولید/فروش از دست‌رفته: سطح سرویس می‌تواند **99.999%** باشد.
  - برای سازمان‌های متعارف: حدود **95%** رایج است.
  - حداقل منطقی **50%** است (کمتر از آن معمولاً توجیه ندارد).

#### خروجی‌های کلیدی
- **ROP/Min**: نقطه سفارش (حداقل عملیاتی).  
- **EOQ**: مقدار اقتصادی سفارش.  
- **Max**: در این نسخه **Max = ROP + EOQ** در نظر گرفته می‌شود.  
- **منطق کمبود/مازاد (clamp)**:
  - **shortage_qty = max(ROP − OnHand, 0)** ⇒ فقط وقتی زیر ROP هستیم.
  - **surplus_qty  = max(OnHand − Max, 0)** ⇒ فقط وقتی بالای Max هستیم.
  - **value_shortage = −shortage_qty × C** (منفی)، **value_surplus = surplus_qty × C** (مثبت).
  - همچنین فاصله‌های امضادار برای تحلیل در خروجی‌ها آمده‌اند: `gap_vs_ROP_signed`، `surplus_vs_Max_signed`.

#### قوانین QA (منطق خلاصه)
- **پرت‌ها** با `z_outlier`، **سازگاری سال/ماه** با اختلاف مطلق/نسبی.  
- **EOQ غیرعادی** با نسبت به D و ROP.  
- **LT پرنوسان** با σ_LT/میانگین.  
- **مدل پواسون** برای مصرف‌های بسیار کم (λ=D×LT̄).  
- **سلامت موجودی**: کمبود شدید نسبت به ROP، یا مازاد شدید نسبت به Max.

> برای توضیح مفصل هر فیلد، به تب **تنظیمات QA** بروید و روی آیکون ❔ همان فیلد قرار بگیرید.
""")


# ====================== TAB: ADMIN (only if admin) ======================
if is_admin:
    with tab_admin:
        admin_user_panel()
