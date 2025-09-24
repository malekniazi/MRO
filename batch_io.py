# -*- coding: utf-8 -*-
"""
batch_io.py — Clean (No export)
- Reads Inputs/History/Prices from Excel
- Derives demand (D) and lead time (LT) stats from multiple modes
- No Excel/PDF writers here
"""
from __future__ import annotations
from typing import Tuple, Optional
import pandas as pd, numpy as np
from core_calcs import pert_mean, pert_std

INPUTS_SHEET="Inputs"; HISTORY_SHEET="History"; PRICES_SHEET="Prices"

REQUIRED_COLS = [
 "item_code","item_desc","method",
 "dem_mode","dem_years","dem_a","dem_m","dem_b",
 "lt_mode","lt_unit","lt_samples","lt_a","lt_m","lt_b",
 "service_level","Z","A","C","i","on_hand"
]

def _parse_list_floats(s):
    if s is None or (isinstance(s,str) and s.strip()==""): return []
    if isinstance(s,(int,float)): return [float(s)]
    if isinstance(s,str):
        vals=[]
        for p in s.split(","):
            p=p.strip()
            if not p: continue
            try: vals.append(float(p))
            except: pass
        return vals
    return []

def derive_D_from_inputs(row: pd.Series) -> tuple[float,float]:
    mode=str(row.get("dem_mode") or "").strip().lower()
    if mode=="years":
        vals=_parse_list_floats(row.get("dem_years"))
        if len(vals)==0: return 0.0,0.0
        if len(vals)==1: return float(vals[0]),0.0
        arr=np.array(vals,dtype=float)
        return float(arr.mean()), float(arr.std(ddof=1))
    elif mode=="expert":
        a=float(row.get("dem_a") or 0.0); m=float(row.get("dem_m") or 0.0); b=float(row.get("dem_b") or 0.0)
        return float(pert_mean(a,m,b)), float(pert_std(a,b))
    else:
        D=float(row.get("D_annual") or 0.0); s=float(row.get("D_std") or 0.0)
        return D,s

def derive_LT_from_inputs(row: pd.Series) -> tuple[float,float]:
    unit = str(row.get("lt_unit") or "").strip().lower()  # "months" | "years" | ""
    to_years = (lambda x: x/12.0) if unit == "months" else (lambda x: x)

    mode=str(row.get("lt_mode") or "").strip().lower()
    if mode=="samples":
        vals=_parse_list_floats(row.get("lt_samples"))
        vals=[to_years(v) for v in vals]
        if len(vals)>1:
            arr=np.array(vals,dtype=float)
            return float(arr.mean()), float(arr.std(ddof=1))
        elif len(vals)==1:
            return float(vals[0]), 0.0
        else:
            return 0.0, 0.0
    elif mode=="expert":
        a=float(row.get("lt_a") or 0.0); m=float(row.get("lt_m") or 0.0); b=float(row.get("lt_b") or 0.0)
        a=to_years(a); m=to_years(m); b=to_years(b)
        return float(pert_mean(a,m,b)), float(pert_std(a,b))
    else:
        # LT_mean/LT_std if directly provided (assumed in years)
        return float(row.get("LT_mean") or 0.0), float(row.get("LT_std") or 0.0)

def read_inputs_xlsx(path: str) -> Tuple[pd.DataFrame, Optional[pd.DataFrame], Optional[pd.DataFrame]]:
    xls=pd.ExcelFile(path)
    if INPUTS_SHEET not in xls.sheet_names: raise ValueError(f"Sheet '{INPUTS_SHEET}' یافت نشد.")
    df_inputs=xls.parse(INPUTS_SHEET)
    for c in REQUIRED_COLS:
        if c not in df_inputs.columns: df_inputs[c]=np.nan

    D_means=[]; D_stds=[]; LT_means=[]; LT_stds=[]
    for _,r in df_inputs.iterrows():
        Dm,Ds=derive_D_from_inputs(r)
        LTm,LTs=derive_LT_from_inputs(r)
        D_means.append(Dm); D_stds.append(Ds); LT_means.append(LTm); LT_stds.append(LTs)
    df_inputs["D_annual_calc"]=D_means; df_inputs["D_std_calc"]=D_stds
    df_inputs["LT_mean_calc"]=LT_means; df_inputs["LT_std_calc"]=LT_stds

    df_hist=df_prices=None
    if HISTORY_SHEET in xls.sheet_names:
        df_hist=xls.parse(HISTORY_SHEET)
        if "period" in df_hist.columns: df_hist["period"]=df_hist["period"].astype(str)
    if PRICES_SHEET in xls.sheet_names:
        df_prices=xls.parse(PRICES_SHEET)
        if "period" in df_prices.columns: df_prices["period"]=df_prices["period"].astype(str)
    return df_inputs, df_hist, df_prices
