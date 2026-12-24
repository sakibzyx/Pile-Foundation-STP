"""
Unit End bearing module.
BNBC 2020, Part VI, Chapter 3, Section 3.10.1.13
BNBC 2020, Part VI, Chapter 3, Section 3.10.1.16
BNBC 2020, Part VI, Chapter 3, Section 3.10.4.5
BNBC 2020, Part VI, Chapter 3, Section 3.10.4.7
"""

import math

# soil: (k, limit per N60 or None, absolute cap)

BEARING = {
    "Bored" : {"Cohesive": (25, None, 4000), "Sand": (15, 150, 4000),
               "Non-Plastic Silt": (10, 100, 4000)},
    "Driven": {"Cohesive": (45, None, 4000), "Sand": (40, 400, 11000),
               "Non-Plastic Silt": (30, 300, 11000)},
}

def unit_bearing(pile: str, soil: str, n: float, length: float, diameter: float) -> float:
    if diameter <= 0:
        raise ValueError("Diameter must be positive.")
    k, per_n, cap = BEARING[pile][soil]
    if per_n is None:
        return min(k*n, cap)
    return min(k*n*length/diameter, per_n*n, cap)

def tip_area(diameter: float) -> float:
    return math.pi * diameter ** 2 / 4