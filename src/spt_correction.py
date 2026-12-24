"""
SPT correction module.
Variations of correction factors recommended by Seed et al. (1985) & Skempton (1986)
"""

SAMPLER = {
    "Standard": 1.0,
    "Liner - dense sand/clay": 0.8,
    "Liner - loose sand": 0.9,
}
def hammer_percentage(eta_h: float) -> float:
    return eta_h * 100 if eta_h <= 1 else eta_h

def borehole_factor(mm: float) -> float:
    if 60<= mm <= 120:
        return 1.0
    if mm == 150:
        return 1.05
    if mm == 200:
        return 1.15
    raise ValueError("Borehole diameter must be 60-120, 150 or 200 mm.")

def rod_factor(rod_m: float) -> float:
    if rod_m > 10:
        return 1.0
    if rod_m >= 6:
        return 0.95
    if rod_m >= 4:
        return 0.85
    else:
        return 0.75
def n60(nf: float, eta_h: float, eta_b: float, eta_s: float, eta_r: float) -> float:
    return nf * hammer_percentage(eta_h) * eta_b * eta_s * eta_r / 60

def average(values: list[float]) -> float:
    if not values:
        raise ValueError("No SPT values to average.")
    return sum(values) / len(values)