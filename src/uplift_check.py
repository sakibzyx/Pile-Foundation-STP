"""
Uplift Capacity module
BNBC 2020, Part VI, Chapter 3, Section 3.10.1.10
"""
def ultimate_uplift_capacity(qs: float, w: float) -> float:
    return 0.7*qs + w

def uplift_check(applied_tensile_load: float, allowable_uplift_capacity: float) -> str:
    """Compare the applied ETABS tension with allowable uplift resistance."""
    return "SAFE" if applied_tensile_load <= allowable_uplift_capacity else "UNSAFE"