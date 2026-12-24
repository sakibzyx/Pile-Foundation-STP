"""
Critical depth module.
BNBC 2020, Part VI, Chapter 3, Section 3.10.1.15
"""

MULTIPLIER = {
    "Very Loose": 10, 
    "Loose": 10, 
    "Medium Dense": 15, 
    "Dense":20, 
    "Very Dense": 20
}

def critical_depth(soil: str, density: str, diameter: float) -> float | None:
    return MULTIPLIER[density] * diameter if soil.strip().casefold() == "sand" else None
