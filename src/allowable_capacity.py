"""
Allowable Capacity module
BNBC 2020, Part VI, Chapter 3, Section 3.10.1.10
"""
def allowable_capacity(qult: float, fs: float) -> float:
    if fs <=0:
        raise ValueError("FS must be positive.")
    return qult / fs