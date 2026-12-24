"""
Calculations module.
"""

import pandas as pd
from . import spt_correction as spt
from .allowable_capacity import allowable_capacity
from .pile_weight import pile_weight
from .uplift_check import ultimate_uplift_capacity
from .end_bearing import unit_bearing, tip_area
from .skin_friction import unit_friction, shaft_area
from .pile_capacity import ultimate_capacity
from .soil_classification import classify
from .critical_depth import critical_depth
from .input_validator import validate_borehole, validate_project

PILES = ("Bored", "Driven")

def correct(df: pd.DataFrame, p:dict) -> pd.DataFrame:
    df = df.copy()
    df["eta_H"] = spt.hammer_percentage(p["eta_h"])
    df["eta_B"] = spt.borehole_factor(p["bore_mm"])
    df["eta_S"] = spt.SAMPLER[p["sampler"]]
    df["eta_R"] = df["Depth"].map(spt.rod_factor)
    df["N60"] = [spt.n60(r.Field_SPT, p["eta_h"], r.eta_B, r.eta_S, r.eta_R)
                 for r in df.itertuples()]
    df["Class"] = [classify(r.Soil_Type, r.Field_SPT) for r in df.itertuples()]
    return df

def analyse_borehole(name: str, raw: pd.DataFrame, p: dict) -> dict:
    D, L = p["diameter"], p["length"]
    df = correct(validate_borehole(name, raw, L), p)
    shaft = df[df.Top < L - 1e-6].copy()
    shaft["Length"] = shaft.Bottom.clip(upper=L) - shaft.Top
    # A stratum is a run of consecutive rows of the same soil type.
    shaft["Stratum"] = (shaft.Soil_Type != shaft.Soil_Type.shift()).cumsum()
    tip = shaft.iloc[-1]  # row with Top < L <= Bottom
    dc = critical_depth(tip.Soil_Type, tip.Class, D)
    l_eff = min(L, dc) if dc and p.get("apply_dc", True) else L
    w = pile_weight(D, L, p["density"])

    notes = []
    below = df[df.Top >= tip.Bottom - 1e-6]
    if below.empty and tip.Bottom - L < 3 * D:
        notes.append("Less than 3D of soil data below the pile tip: confirm tip conditions.")
    elif not below.empty and below.iloc[0].Top - L < 3 * D and below.iloc[0].N60 < tip.N60:
        notes.append("Weaker layer within 3D below the tip: not covered by the PDF, check it.")

    result = {"name": name, "data": df, "n_avg": spt.average(list(shaft.N60)),
              "n_tip": tip.N60, "tip_soil": tip.Soil_Type, "dc": dc, "l_eff": l_eff,
              "w": w, "notes": notes, "piles": {}}
    shaft_n_avg = result["n_avg"]
    for pile in PILES:
        layers = []
        for _, g in shaft.groupby("Stratum"):
            soil = g.Soil_Type.iloc[0]
            fs_unit = unit_friction(pile, soil, shaft_n_avg)
            area = shaft_area(D, g.Length.sum())
            layers.append({"Top": g.Top.iloc[0], "Bottom": g.Top.iloc[0] + g.Length.sum(),
                           "Soil": soil, "N_avg": shaft_n_avg, "fs": fs_unit, "As": area,
                           "Qs": area * fs_unit})
        qs = sum(x["Qs"] for x in layers)
        fb = unit_bearing(pile, tip.Soil_Type, tip.N60, l_eff, D)
        qb = tip_area(D) * fb
        qult = ultimate_capacity(qs, qb, w)
        if qult <= 0:
            notes.append(f"{pile}: Qult is not positive - design invalid.")
        pile_result = {
            "layers": layers, "Qs": qs, "fb": fb, "Ab": tip_area(D), "Qb": qb, "W": w,
            "Qult": qult,
            "Qallow": allowable_capacity(qult, p["fs"]) if qult > 0 else 0.0}
        if pile == "Driven":
            uplift_ultimate = ultimate_uplift_capacity(qs, w)
            pile_result["UpliftUltimate"] = uplift_ultimate
            pile_result["UpliftAllowable"] = allowable_capacity(uplift_ultimate, p["fs"])
        result["piles"][pile] = pile_result
    return result

def analyse_all(boreholes: dict, p: dict) -> list[dict]:
    validate_project(p)
    results = []
    for name, raw in boreholes.items():
        result = analyse_borehole(name, raw, p)
        depth_results = {}
        for depth in result["data"]["Depth"]:
            trial_p = {**p, "length": float(depth)}
            trial_result = analyse_borehole(name, raw, trial_p)
            depth_results[float(depth)] = trial_result["piles"]
        result["depth_results"] = depth_results
        results.append(result)
    return results
