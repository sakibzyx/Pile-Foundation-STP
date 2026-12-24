"""
Input validator module.
Validate project and borehole inputs.
"""

import math
import pandas as pd
from .input_reader import COLUMNS
from .spt_correction import borehole_factor, SAMPLER

SOILS = {"cohesive": "Cohesive", "sand": "Sand", "non-plastic silt": "Non-Plastic Silt"}
TOL = 1e-6

def validate_project(p: dict) -> None:
    for key in ("diameter", "length", "fs", "density", "eta_h", "bore_mm"):
        if not (math.isfinite(p[key]) and p[key] > 0):
            raise ValueError(f"{key} must be a positive number.")
    if p["fs"] < 1:
        raise ValueError("Factor of safety must be at least 1.")
    if not (p["eta_h"] <= 1 or 30 <= p["eta_h"] <= 100):
        raise ValueError("Hammer efficiency: give a fraction (0.60) or percent (60).")
    if p["sampler"] not in SAMPLER:
        raise ValueError("Unknown sampler type.")
    borehole_factor(p["bore_mm"])

def validate_borehole(name: str, df: pd.DataFrame, length: float) -> pd.DataFrame:
    """Return a clean copy with Top and Bottom columns. Raise ValueError listing all faults."""
    missing = [c for c in COLUMNS if c not in df.columns]
    if missing or df.empty:
        raise ValueError(f"{name}: missing columns {missing}" if missing else f"{name}: no data")
    df, errors = df[COLUMNS].copy(), []
    for col in ("Depth", "Layer_Thickness", "Field_SPT"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
        for i, v in df[col].items():
            bad = not math.isfinite(v) or v < 0 or (col != "Field_SPT" and v == 0)
            if bad:
                errors.append(f"row {i + 2}: invalid or missing {col}")
    soil = df["Soil_Type"].astype(str).str.strip().str.lower()
    errors += [f"row {i + 2}: unknown soil type" for i in df.index[~soil.isin(SOILS)]]
    df["Soil_Type"] = soil.map(SOILS)
    if df["Depth"].duplicated().any():
        errors.append("duplicate depths")
    if errors:
        raise ValueError(f"{name}: " + "; ".join(errors))
    df["Bottom"] = df["Layer_Thickness"].cumsum()
    df["Top"] = df["Bottom"] - df["Layer_Thickness"]
    for i, r in df.iterrows():
        if not r.Top - TOL <= r.Depth <= r.Bottom + TOL:
            errors.append(f"row {i + 2}: test depth {r.Depth} is outside its layer "
                          f"{r.Top:.2f}-{r.Bottom:.2f} m (gap or wrong order)")
    if df["Bottom"].iloc[-1] + TOL < length:
        errors.append(f"pile tip {length} m is below the data ({df['Bottom'].iloc[-1]:.2f} m)")
    if errors:
        raise ValueError(f"{name}: " + "; ".join(errors))
    return df