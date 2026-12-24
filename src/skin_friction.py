"""
Unit Skin friction module.
BNBC 2020, Part VI, Chapter 3, Section 3.10.1.13
BNBC 2020, Part VI, Chapter 3, Section 3.10.1.16
BNBC 2020, Part VI, Chapter 3, Section 3.10.4.5
BNBC 2020, Part VI, Chapter 3, Section 3.10.4.7
"""

import math

SKIN = {
    "Bored": {"Cohesive": (1.2, 70), "Sand": (1.0, 60),
              "Non-Plastic Silt": (0.9, 60)},
    "Driven": {"Cohesive": (1.8, 70), "Sand": (2.0, 60),
              "Non-Plastic Silt": (1.7, 60)},   
}
def unit_friction(pile: str, soil: str, n_avg: float) -> float:
    k, cap = SKIN[pile][soil]
    return min(k * n_avg, cap)
def shaft_area(diameter: float, length: float) -> float:
    return math.pi * diameter * length