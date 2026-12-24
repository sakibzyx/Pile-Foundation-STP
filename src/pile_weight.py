"""
Pile weight module
BNBC 2020, Part VI, Chapter 3, Section 3.10.1.10
"""

import math

def pile_weight(diameter: float, length: float, density: float) -> float:
    return math.pi/4 * diameter ** 2 * length * density * 9.81 / 1000