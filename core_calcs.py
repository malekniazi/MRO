# -*- coding: utf-8 -*-
"""
core_calcs.py — PAMCO Inventory Calculator (Final)
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, Dict, Any, Iterable
import math

SERVICE_TO_Z = {
    0.84: 1.000, 0.90: 1.282, 0.95: 1.645, 0.97: 1.880,
    0.98: 2.054, 0.99: 2.326, 0.995: 2.576, 0.997: 2.747,
    0.998: 2.878, 0.999: 3.090, 0.9999: 3.719,
}

def approx_ppf(p: float) -> float:
    if p <= 0.0: return float("-inf")
    if p >= 1.0: return float("inf")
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

def z_from_service(service: Optional[float], z_override: Optional[float]) -> float:
    if z_override is not None and z_override > 0: return float(z_override)
    if service is not None and 0 < service < 1:
        closest = min(SERVICE_TO_Z.keys(), key=lambda k: abs(k - service))
        if abs(closest - service) <= 0.001: return SERVICE_TO_Z[closest]
        return approx_ppf(service)
    return SERVICE_TO_Z[0.95]

def pert_mean(a: float, m: float, b: float) -> float:
    return (float(a) + 4.0 * float(m) + float(b)) / 6.0

def pert_std(a: float, b: float) -> float:
    return (float(b) - float(a)) / 4.0

def samples_mean_std(samples: Iterable[float]) -> tuple[float, float]:
    arr=[float(x) for x in samples if x is not None]
    if len(arr)==0: return 0.0, 0.0
    if len(arr)==1: return arr[0], 0.0
    mean=sum(arr)/len(arr)
    var=sum((x-mean)**2 for x in arr)/(len(arr)-1)
    return mean, math.sqrt(max(var,0.0))

def eoq(A: float, D: float, i: float, C: float) -> float:
    A=float(max(A,0.0)); D=float(max(D,0.0)); i=float(max(i,0.0)); C=float(max(C,1e-12))
    if i==0 or D==0: return 0.0
    return math.sqrt((2.0*A*D)/(i*C))

def ss_normal(D_mean: float, LT_mean: float, D_std: Optional[float], LT_std: Optional[float], z: float) -> float:
    D_mean=max(D_mean,0.0); LT_mean=max(LT_mean,0.0); z=max(z,0.0)
    if D_mean==0 or LT_mean==0 or z==0: return 0.0
    if (D_std is None or D_std<0) and (LT_std is None or LT_std<0):
        return z*math.sqrt(max(D_mean,0.0))*math.sqrt(max(LT_mean,0.0))
    if D_std is None or D_std<0: D_std=0.0
    if LT_std is None or LT_std<0: LT_std=0.0
    variance=(D_std**2)*LT_mean + (D_mean**2)*(LT_std**2)
    return z*math.sqrt(max(variance,0.0))

def ss_poisson(D_mean: float, LT_mean: float, z: float) -> float:
    D_mean=max(D_mean,0.0); LT_mean=max(LT_mean,0.0)
    lam=D_mean*LT_mean
    if lam<=0 or z<=0: return 0.0
    return z*math.sqrt(lam)

def rop(D_mean: float, LT_mean: float, ss: float) -> float:
    return max(D_mean,0.0)*max(LT_mean,0.0)+max(ss,0.0)

def min_max(rop_val: float, eoq_val: float) -> tuple[float, float]:
    rop_val=max(rop_val,0.0); eoq_val=max(eoq_val,0.0)
    return rop_val, rop_val+eoq_val

@dataclass
class CalcParams:
    method: str
    D_annual: float
    D_std: Optional[float]
    LT_mean: float
    LT_std: Optional[float]
    A: float
    C: float
    i: float
    on_hand: float = 0.0
    service_level: Optional[float]=None
    z: Optional[float]=None

def calc_all(params: CalcParams) -> Dict[str, Any]:
    method=(params.method or "normal").strip().lower()
    z_val=z_from_service(params.service_level, params.z)
    D=max(float(params.D_annual or 0),0.0)
    LTm=max(float(params.LT_mean or 0),0.0)
    A=max(float(params.A or 0),0.0)
    C=max(float(params.C or 0),0.0)
    i=max(float(params.i or 0),0.0)
    on_hand=max(float(params.on_hand or 0),0.0)

    if method not in ("normal","poisson"): method="normal"
    ss = ss_poisson(D,LTm,z_val) if method=="poisson" else ss_normal(D,LTm,params.D_std,params.LT_std,z_val)
    eoq_val=eoq(A,D,i,C); rop_val=rop(D,LTm,ss); min_v,max_v=min_max(rop_val,eoq_val)

    surplus = on_hand - max_v     # مثبت ⇒ مازاد
    shortage = on_hand - rop_val  # منفی ⇒ کمبود

    status = "در محدوده"
    if shortage < 0: status = "کمبود نسبت به ROP"
    elif surplus > 0: status = "مازاد نسبت به Max"

    return {
        "method": method, "D": D, "LT": LTm, "Z": z_val,
        "SS": ss, "ROP": rop_val, "EOQ": eoq_val, "Min": min_v, "Max": max_v,
        "on_hand": on_hand, "surplus_vs_Max": surplus, "gap_vs_ROP": shortage, "status": status
    }
