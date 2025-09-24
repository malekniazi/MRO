# -*- coding: utf-8 -*-
from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Any, List, Optional
import math, numpy as np, pandas as pd

@dataclass
class QaFlag:
    item_code: str
    rule_id: str
    severity: str   # CRITICAL | MAJOR | MINOR
    reason: str
    evidence: Dict[str, Any]
    advice: str

# =========================
# Thresholds (قابل تنظیم)
# =========================
DEFAULT_THRESHOLDS = {
    # سری زمانی ماهانه
    "cv_flat_ts": 0.05,            # CV سالانه از تجمیع ماهانه اگر خیلی کوچک باشد
    "jump_multiplier": 5.0,        # نسبت جهش سال آخر نسبت به میانهٔ قبلی‌ها
    "month_share_spike": 0.60,     # تمرکز >60% در یک ماه
    "z_outlier": 3.0,              # zscore پرت
    "gap_p95_months": 12,          # فاصلهٔ بدون مصرف (ماه) در صدک 95

    # سازگاری سالانه و ماهانه
    "annual_month_delta_abs": 1,   # |Σماهانه - D| (مطلق)
    "annual_month_delta_rel": 0.01,# یا درصدی از D

    # اقتصادی/مالی
    "price_vs_order_ratio": 0.1,   # C نسبت به A (C << A)
    "eoq_gt_D_multiplier": 1.0,    # EOQ > D
    "eoq_high_multiplier": 2.0,    # EOQ بسیار بزرگ نسبت به D
    "max_i": 0.5,                  # i خیلی بزرگ
    "min_i_suspect": 0.02,         # i خیلی کوچک (EC-06)

    # لیدتایم
    "lt_std_vs_mean": 1.5,         # σ_LT نسبت به LT̄
    "lt_samples_min": 3,           # حداقل n برای حالت samples (LT-03)
    "lt_zero_std_n": 4,            # n آستانه برای «همه مقادیر یکسان» (LT-04)

    # نتایج
    "max_ratio_max_to_D": 1.5,     # Max نسبت به D
    "rop_vs_meanlt_multiplier": 3.0, # ROP > m * (D*LT)  (RS-03)
    "eoq_vs_rop_fraction": 0.05,   # EOQ < 5% ROP (RS-04)

    # انتخاب مدل
    "lambda_poisson_switch": 0.5,  # اگر D*LT کم باشد نرمال مناسب نیست

    # سالانه (بدون ماهانه)
    "annual_cv_high": 1.0,             # CV سالانه بالا
    "annual_jump_multiplier": 4.0,     # جهش سال آخر نسبت به میانهٔ قبل
    "annual_zero_years_for_spike": 2,  # حداقل سال صفر قبل از جهش
    "annual_trend_slope_min": 0.5,     # شیب روند سالانه (نسبی) برای AN-03 (اختیاری)
}

# فلگ‌های موجودی
INVENTORY_THRESHOLDS = {
    "severe_shortage_fraction": 0.5,  # on_hand < 50% ROP => CRITICAL
    "severe_surplus_multiplier": 2.0, # on_hand > 2× Max => MAJOR
}

# پیش‌فرض قوانین قابل روشن/خاموش
FEATURE_FLAGS_DEFAULT = {
    "SV02_check_service_z_consistency": True,   # بررسی همخوانی Service vs Z
    "EC06_low_carry_rate": True,                # i خیلی کوچک
    "LT03_min_samples": True,                   # n نمونه‌های LT کم
    "LT04_zero_std_many_samples": True,         # LT های یکسان
    "INV_health_checks": True,                  # سلامت موجودی
    "AN03_trend_check": False,                  # روند سالانه (اختیاری، False پیش‌فرض)
}

# =========================
# Helper functions
# =========================
def year_cv_from_monthly(monthly: pd.Series) -> float:
    if monthly is None or monthly.empty:
        return float("nan")
    df = monthly.reset_index()
    if "period" not in df.columns:
        return float("nan")
    df["year"] = df["period"].astype(str).str.slice(0, 4)
    sums = df.groupby("year")[monthly.name].sum()
    if len(sums) < 2:
        return float("nan")
    mean = sums.mean()
    std = sums.std(ddof=1)
    return (std / mean) if mean > 0 else float("inf")

def calc_gaps_in_months(monthly: pd.Series) -> List[int]:
    gaps=[]; gap=0
    for v in monthly.fillna(0).values:
        if v <= 0:
            gap += 1
        else:
            if gap>0: gaps.append(gap); gap=0
    if gap>0: gaps.append(gap)
    return gaps

def _to_float_list(x):
    if x is None: return []
    if isinstance(x, (list, tuple)):
        out=[]
        for v in x:
            try: out.append(float(v))
            except: pass
        return out
    if isinstance(x, str):
        out=[]
        for p in x.split(","):
            p=p.strip()
            if not p: continue
            try: out.append(float(p))
            except: pass
        return out
    try:
        return [float(x)]
    except:
        return []

def _service_to_z_approx(service: float) -> float:
    if not (0 < service < 1): return float("nan")
    from math import sqrt, log
    p = service
    a=[-3.969683028665376e+01,2.209460984245205e+02,-2.759285104469687e+02,1.383577518672690e+02,-3.066479806614716e+01,2.506628277459239e+00]
    b=[-5.447609879822406e+01,1.615858368580409e+02,-1.556989798598866e+02,6.680131188771972e+01,-1.328068155288572e+01]
    c=[-7.784894002430293e-03,-3.223964580411365e-01,-2.400758277161838e+00,-2.549732539343734e+00,4.374664141464968e+00,2.938163982698783e+00]
    d=[ 7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00]
    plow=0.02425; phigh=1-plow
    if p < plow:
        q=math.sqrt(-2*math.log(p))
        return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    if p > phigh:
        q=math.sqrt(-2*math.log(1-p))
        return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    q=p-0.5; r=q*q
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5]) * q / (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)

# =========================
# Main QA
# =========================
def run_qa_for_item(
    item_code: str,
    inputs_row: Dict[str, Any],
    results_row: Dict[str, Any],
    monthly_history: Optional[pd.Series]=None,
    price_history: Optional[pd.Series]=None,
    thresholds: Optional[Dict[str, Any]]=None,
    feature_flags: Optional[Dict[str, bool]]=None
) -> List[QaFlag]:
    """تولید لیست فلگ‌های QA برای یک آیتم با آستانه‌ها و فلگ‌های قابل‌تنظیم توسط کاربر"""
    thr = dict(DEFAULT_THRESHOLDS)
    if thresholds: thr.update(thresholds)

    feats = dict(FEATURE_FLAGS_DEFAULT)
    if feature_flags: feats.update(feature_flags)

    flags: List[QaFlag] = []

    # --------- داده‌های ورودی/خروجی
    D = float(inputs_row.get("D_annual") or results_row.get("D") or 0.0)
    LT_mean = float(inputs_row.get("LT_mean") or results_row.get("LT") or 0.0)
    LT_std = inputs_row.get("LT_std", None)
    LT_std = float(LT_std) if LT_std not in (None, "") else None
    A = inputs_row.get("A", 0.0); A = float(A) if A not in (None,"") else 0.0
    C = inputs_row.get("C", 0.0); C = float(C) if C not in (None,"") else 0.0
    i = inputs_row.get("i", 0.0); i = float(i) if i not in (None,"") else 0.0
    method = (inputs_row.get("method") or results_row.get("method") or "normal").lower()
    Z = float(results_row.get("Z") or 0.0)
    SS = float(results_row.get("SS") or 0.0)
    ROP = float(results_row.get("ROP") or 0.0)
    EOQ = float(results_row.get("EOQ") or 0.0)
    Min = float(results_row.get("Min") or 0.0)
    Max = float(results_row.get("Max") or 0.0)
    on_hand = float(results_row.get("on_hand") or 0.0)

    # --------- sanity چک‌های پایه + ورودی‌های نامعتبر
    keyvals = {"D":D, "LT_mean":LT_mean, "A":A, "C":C, "i":i}
    for key,val in keyvals.items():
        if val is None or (isinstance(val,float) and (math.isnan(val) or math.isinf(val))):
            flags.append(QaFlag(item_code,"UN-03","CRITICAL",
                                f"مقدار {key} نامعتبر (NaN/inf/None).",
                                {"key":key,"value":str(val)},"ورودی را کامل و معتبر کنید."))

    for key, val in [("D", D), ("LT_mean", LT_mean), ("A", A), ("C", C), ("i", i)]:
        if val < 0:
            flags.append(QaFlag(item_code, "UN-02", "CRITICAL",
                                f"مقدار {key} منفی است.",
                                {"key": key, "value": val},
                                "ورودی را اصلاح کنید."))

    if LT_mean <= 0:
        flags.append(QaFlag(item_code, "LT-01", "CRITICAL",
                            "میانگین Lead Time نامعتبر (≤0).",
                            {"LT_mean": LT_mean},
                            "ورودی LT را بازبینی کنید."))

    if LT_std is not None and LT_mean > 0 and LT_std > thr["lt_std_vs_mean"] * LT_mean:
        flags.append(QaFlag(item_code, "LT-02", "MAJOR",
                            "پراکندگی Lead Time نسبت به میانگین بسیار زیاد است.",
                            {"LT_mean": LT_mean, "LT_std": LT_std},
                            "ریسک بالا—Z/روش را بازبینی کنید."))

    # LT-03: n نمونه‌های LT خیلی کم (اختیاری)
    if feats["LT03_min_samples"]:
        lt_samples = inputs_row.get("lt_samples", None)
        if lt_samples:
            n = len(_to_float_list(lt_samples))
            if n < thr["lt_samples_min"]:
                flags.append(QaFlag(item_code,"LT-03","MINOR",
                                    "تعداد نمونه‌های LT کمتر از حد پیشنهادی است.",
                                    {"n_samples": n, "min_required": thr["lt_samples_min"]},
                                    "نمونه‌های بیشتری برای برآورد σLT وارد کنید یا روش خبرگی را به‌کار ببرید."))
            if feats["LT04_zero_std_many_samples"] and n >= thr["lt_zero_std_n"]:
                vals = _to_float_list(lt_samples)
                if len(vals) >= thr["lt_zero_std_n"] and np.std(vals, ddof=1) == 0 and np.mean(vals) > 0:
                    flags.append(QaFlag(item_code,"LT-04","MAJOR",
                                        "نمونه‌های LT همه یکسانند (σ≈0) با n بزرگ.",
                                        {"n_samples": n, "std": 0.0, "mean": float(np.mean(vals))},
                                        "کیفیت داده پایین/خطای ثبت احتمالی."))

    if not (0.0 <= Z <= 4.0):
        flags.append(QaFlag(item_code, "SV-01", "MAJOR",
                            "مقدار Z خارج از محدوده رایج [0,4] است.",
                            {"Z": Z},
                            "Z یا سطح سرویس را اصلاح کنید."))

    # SV-02: همخوانی Service vs Z (اختیاری)
    if feats["SV02_check_service_z_consistency"]:
        s = inputs_row.get("service_level", None)
        try:
            s = float(s) if s not in (None,"") else None
        except:
            s = None
        if s is not None and 0 < s < 1:
            z_from_s = _service_to_z_approx(s)
            if not math.isnan(z_from_s) and abs(z_from_s - Z) > 0.15:
                flags.append(QaFlag(item_code,"SV-02","MINOR",
                                    "Service-Level با Z سازگار نیست.",
                                    {"service_level": s, "Z": Z, "Z_from_service": float(z_from_s)},
                                    "یکی را مرجع قرار دهید (ترجیحاً Service-Level)."))

    # i خیلی کوچک (EC-06، اختیاری)
    if feats["EC06_low_carry_rate"] and 0 <= i < thr["min_i_suspect"]:
        flags.append(QaFlag(item_code,"EC-06","MINOR",
                            "نرخ نگهداری i غیرواقعی پایین به نظر می‌رسد.",
                            {"i": i, "min_i_suspect": thr["min_i_suspect"]},
                            "فرض مالی i را بازبینی کنید."))

    if i < 0 or i > thr["max_i"]:
        flags.append(QaFlag(item_code, "EC-04", "MAJOR",
                            "نرخ نگهداری i غیرواقعی به نظر می‌رسد.",
                            {"i": i, "max_i": thr["max_i"]},
                            "فرض مالی i را بازبینی کنید."))

    if A > 0 and C >= 0 and C < thr["price_vs_order_ratio"] * A and EOQ > thr["eoq_gt_D_multiplier"] * D:
        flags.append(QaFlag(item_code, "EC-01", "CRITICAL",
                            "C ≪ A و EOQ > D — احتمال تعریف نادرست سفارش.",
                            {"A": A, "C": C, "EOQ": EOQ, "D": D},
                            "A، C، D را بازبینی کنید."))

    if D > 0 and (EOQ < 1 or EOQ > thr["eoq_high_multiplier"] * D):
        flags.append(QaFlag(item_code, "EC-02", "MAJOR",
                            "EOQ غیرمنطقی (خیلی کوچک/بزرگ).",
                            {"EOQ": EOQ, "D": D},
                            "A,i,C و روش را بازبینی کنید."))

    # EC-05: EOQ صفر/خیلی کوچک به دلیل پارامترهای هزینه‌ای
    if EOQ <= 0 and (A <= 0 or i <= 0 or C <= 0) and D > 0:
        flags.append(QaFlag(item_code,"EC-05","MAJOR",
                            "EOQ صفر/خیلی کوچک به‌خاطر پارامترهای هزینه‌ای (A/i/C).",
                            {"EOQ": EOQ, "A": A, "i": i, "C": C, "D": D},
                            "A، i و C را مقداردهی/بازبینی کنید."))

    lam = D * LT_mean
    if method == "normal" and lam < thr["lambda_poisson_switch"]:
        flags.append(QaFlag(item_code, "UN-01", "MAJOR",
                            "λ=D×LT پایین است؛ Normal مناسب نیست.",
                            {"lambda": lam},
                            "Poisson را در نظر بگیرید."))

    if ROP < 0 or Min > Max or SS > ROP:
        flags.append(QaFlag(item_code, "RS-01", "CRITICAL",
                            "نتایج ناسازگار: ROP<0 یا Min>Max یا SS>ROP.",
                            {"SS": SS, "ROP": ROP, "Min": Min, "Max": Max},
                            "ورودی‌ها و روش را بازبینی کنید."))

    if D > 0 and Max > thr["max_ratio_max_to_D"] * D:
        flags.append(QaFlag(item_code, "RS-02", "MINOR",
                            "Max نسبت به D بسیار بزرگ است.",
                            {"Max": Max, "D": D},
                            "خطر قفل سرمایه—پارامترها را مرور کنید."))

    # RS-03: ROP خیلی بزرگ نسبت به D×LT
    if D > 0 and LT_mean > 0:
        if ROP > thr["rop_vs_meanlt_multiplier"] * (D * LT_mean):
            flags.append(QaFlag(item_code,"RS-03","MAJOR",
                                "ROP بسیار بزرگ نسبت به D×LT.",
                                {"ROP": ROP, "D*LT": D*LT_mean, "multiplier": thr["rop_vs_meanlt_multiplier"]},
                                "Z یا σها (D/LT) را بازبینی کنید—SS بیش‌برآورد شده است."))

    # RS-04: EOQ خیلی کوچک نسبت به ROP
    if ROP > 0 and EOQ > 0 and EOQ < thr["eoq_vs_rop_fraction"] * ROP:
        flags.append(QaFlag(item_code,"RS-04","MINOR",
                            "EOQ بسیار کوچک نسبت به ROP.",
                            {"EOQ": EOQ, "ROP": ROP, "fraction": thr["eoq_vs_rop_fraction"]},
                            "A یا i/C را بازبینی کنید."))

    # --------- قواعد بر مبنای تاریخچهٔ ماهانه (در صورت وجود)
    if monthly_history is not None and isinstance(monthly_history, pd.Series) and len(monthly_history) > 0:
        cv_y = year_cv_from_monthly(monthly_history)
        if not math.isnan(cv_y) and cv_y < thr["cv_flat_ts"]:
            flags.append(QaFlag(item_code, "TS-01", "MAJOR",
                                "CV سالانه بسیار پایین—ثبات غیرعادی.",
                                {"cv_yearly": float(cv_y)},
                                "ثبت پروژه‌ای/اشتباه احتمالی."))

        df = monthly_history.reset_index()
        df["year"] = df["period"].astype(str).str.slice(0, 4)
        sums = df.groupby("year")[monthly_history.name].sum()

        zeros_years = (sums == 0).sum()
        if zeros_years >= 2 and len(sums) >= 3:
            med_prev = sums.iloc[:-1].replace(0, np.nan).median()
            if not math.isnan(med_prev) and med_prev > 0:
                ratio = sums.iloc[-1] / med_prev
                if ratio > thr["jump_multiplier"]:
                    flags.append(QaFlag(item_code, "TS-02", "CRITICAL",
                                        "چند سال صفر سپس جهش بزرگ.",
                                        {"zeros_years": int(zeros_years),
                                         "ratio_to_median_prev": float(ratio)},
                                        "ماهیت تقاضا/پروژه را بررسی کنید."))

        by_month = df.copy()
        by_month["month"] = by_month["period"].astype(str).str.slice(5, 7)
        share = by_month.groupby("month")[monthly_history.name].sum()
        total = share.sum()
        if total > 0:
            month_max_share = (share / total).max()
            if month_max_share > thr["month_share_spike"]:
                flags.append(QaFlag(item_code, "TS-03", "MAJOR",
                                    "تمرکز مصرف غیرعادی در یک ماه.",
                                    {"max_month_share": float(month_max_share)},
                                    "احتمال ثبت تجمیعی/پروژه‌ای."))

        arr = monthly_history.fillna(0).values.astype(float)
        s = float(arr.std(ddof=1)) if len(arr) > 1 else 0.0
        if s > 0:
            z = np.abs((arr - arr.mean()) / s)
            if (z > thr["z_outlier"]).any():
                flags.append(QaFlag(item_code, "TS-04", "MAJOR",
                                    "نقاط پرت شدید در تاریخچه.",
                                    {"max_abs_z": float(np.max(z))},
                                    "صحت رکوردهای پرت را بررسی کنید."))

        gaps = calc_gaps_in_months(monthly_history)
        if len(gaps) > 0 and np.percentile(gaps, 95) >= thr["gap_p95_months"]:
            flags.append(QaFlag(item_code, "TS-05", "MAJOR",
                                "فواصل طولانی بدون مصرف.",
                                {"p95_gap_months": float(np.percentile(gaps, 95))},
                                "Poisson/Croston را در نظر بگیرید."))

        sum_months = float(monthly_history.fillna(0).sum())
        if D > 0 and abs(sum_months - D) > max(thr["annual_month_delta_abs"], thr["annual_month_delta_rel"] * D):
            flags.append(QaFlag(item_code, "TS-06", "MINOR",
                                "Σماهانه با D سالانه همخوان نیست.",
                                {"sum_months": sum_months, "D_annual": D},
                                "یکسان‌سازی واحد/منبع داده."))

    # --------- قواعد سالانه بدون ماهانه (AN-01..04)
    annual_list = inputs_row.get("annual_list", None)
    annual_vals = _to_float_list(annual_list)
    if len(annual_vals) >= 3:
        arr = np.array(annual_vals, dtype=float)
        mean = float(np.mean(arr))
        std = float(np.std(arr, ddof=1)) if len(arr) > 1 else 0.0
        cv = (std / mean) if mean > 0 else float("inf")

        if mean > 0 and cv > thr["annual_cv_high"]:
            flags.append(QaFlag(
                item_code, "AN-01", "MAJOR",
                "پراکندگی مصرف سالانه (CV) بسیار بالا است.",
                {"cv_annual": float(cv), "mean": mean, "std": std, "years": annual_vals},
                "ماهیت تقاضا/دادهٔ سالانه را بازبینی کنید (پروژه‌ای/ثبت تجمیعی)."
            ))

        zeros_years = int((arr[:-1] == 0).sum())
        if zeros_years >= thr["annual_zero_years_for_spike"]:
            prev_nonzero = arr[:-1][arr[:-1] > 0]
            if prev_nonzero.size > 0:
                med_prev = float(np.median(prev_nonzero))
                if med_prev > 0:
                    ratio = float(arr[-1] / med_prev)
                    if ratio > thr["annual_jump_multiplier"]:
                        flags.append(QaFlag(
                            item_code, "AN-02", "CRITICAL",
                            "چند سال صفر سپس جهش بزرگ در مصرف سالانه.",
                            {"zeros_years": zeros_years, "last_year": float(arr[-1]),
                             "median_prev_nonzero": med_prev, "ratio": ratio, "years": annual_vals},
                            "داده/ماهیت تقاضا را بررسی کنید—احتمال ثبت پروژه‌ای/تجمیعی."
                        ))

        if feats["AN03_trend_check"]:
            t = np.arange(len(arr))
            if len(t) >= 3 and mean > 0:
                slope = float(np.polyfit(t, arr, 1)[0]) / max(mean, 1e-9)
                if abs(slope) >= thr["annual_trend_slope_min"]:
                    flags.append(QaFlag(
                        item_code, "AN-03", "MINOR",
                        "روند سالانه با شیب نسبی بالا.",
                        {"relative_slope": slope, "years": annual_vals},
                        "تغییر کلاس مصرف/سیاست را بررسی کنید."
                    ))

        med = float(np.median(arr))
        if med <= 0 and mean > 0 and cv > thr["annual_cv_high"]:
            flags.append(QaFlag(
                item_code, "AN-04", "MAJOR",
                "نوسان سالانه شدید با میانهٔ بسیار کوچک.",
                {"median": med, "mean": mean, "cv": cv},
                "تقاضا بسیار پراکنده/پروژه‌ای—Poisson/Croston مناسب‌تر است."
            ))

    # --------- سلامت موجودی (اختیاری)
    if feats["INV_health_checks"]:
        if ROP > 0 and on_hand < INVENTORY_THRESHOLDS["severe_shortage_fraction"] * ROP:
            flags.append(QaFlag(
                item_code, "INV-01", "CRITICAL",
                "کمبود شدید موجودی نسبت به ROP.",
                {"on_hand": on_hand, "ROP": ROP, "fraction": INVENTORY_THRESHOLDS["severe_shortage_fraction"]},
                "ریسک توقف—تامین اضطراری/بازنگری ROP."
            ))
        if Max > 0 and on_hand > INVENTORY_THRESHOLDS["severe_surplus_multiplier"] * Max:
            flags.append(QaFlag(
                item_code, "INV-02", "MAJOR",
                "مازاد بسیار زیاد نسبت به Max.",
                {"on_hand": on_hand, "Max": Max, "multiplier": INVENTORY_THRESHOLDS["severe_surplus_multiplier"]},
                "قفل سرمایه—بازنگری سیاست یا فروش/انتقال."
            ))

    # --------- تاریخچه قیمت (CV قیمت بالا)
    if price_history is not None and isinstance(price_history, pd.Series) and len(price_history) > 2:
        prices = price_history.replace(0, np.nan).dropna().values.astype(float)
        if len(prices) > 2:
            cv_price = float(np.std(prices, ddof=1) / max(np.mean(prices), 1e-9))
            if cv_price > 0.8:
                flags.append(QaFlag(item_code, "EC-03", "MAJOR",
                                    "نوسان قیمت بسیار بالا.",
                                    {"cv_price": cv_price},
                                    "واحد/ارز یا پیمانکار را بررسی کنید."))
    return flags
