"""
Soil classification module.
"""

def classify(soil: str, n: float) -> str:
    soil_type = soil.strip().casefold()
    if soil_type == "cohesive":
        if n < 2:
            return "Very Soft"
        if n < 4:
            return "Soft"
        if n < 8:
            return "Medium"
        if n < 15:
            return "Stiff"
        if n <= 30:
            return "Very Stiff"
        return "Hard"

    if soil_type in {"sand", "non-plastic silt"}:
        if n < 4:
            return "Very Loose"
        if n < 10:
            return "Loose"
        if n < 30:
            return "Medium Dense"
        if n <= 50:
            return "Dense"
        return "Very Dense"

    raise ValueError(f"Unknown soil type: {soil}")