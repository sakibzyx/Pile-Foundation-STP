"""
Pile capacity module
BNBC 2020, Part VI, Chapter 3, Section 3.10.1.10
"""

def ultimate_capacity(qs: float, qb: float, w: float) -> float:
    return qs + qb - w