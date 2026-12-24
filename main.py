"""
BNBC 2020, Part VI: Structural Design, Chapter 3: Soil and Foundation
Coordinate inputs, pile analysis, and reporting.
"""

import math
import sys
from pathlib import Path
from src.calculations import analyse_all
from src.input_reader import read_boreholes
from src.spt_correction import SAMPLER
from src.terminal_report import report, report_uplift_check

ROOT = Path(__file__).parent

def ask(label: str, cast=str, default=None):
    while True:
        text = input(f"{label}{f' [{default}]' if default is not None else ''}: ").strip()
        if not text and default is not None:
            return default
        try:
            if text:
                return cast(text)
        except ValueError:
            pass
        print("  Invalid or empty value, try again.")

def ask_applied_tensile_load() -> float | None:
    while True:
        text = input(
            "Enter Applied Tensile Load from ETABS (kN)\n"
            "[Press ENTER to skip uplift verification]: "
        ).strip()
        if not text:
            return None
        try:
            value = float(text)
            if math.isfinite(value) and value > 0:
                return value
        except ValueError:
            pass
        print("  Enter a valid positive numerical value, or press ENTER to skip.")

def main() -> None:
    p = {"name": ask("Project Name"), "location": ask("Project Location"),
         "prepared_by": ask("Prepared By"), "diameter": ask("Pile Diameter (mm)", float) / 1000,
         "length": ask("Pile Length (m)", float), "fs": ask("Factor of Safety", float),
         "density": ask("Pile Concrete Density (kg/m3)", float),
         "eta_h": ask("Hammer efficiency", float, 0.60),
         "bore_mm": ask("Borehole Diameter (mm)", float)}
    names = list(SAMPLER)
    print("Sampler: " + ", ".join(f"{i}. {n}" for i, n in enumerate(names, 1)))
    choice = ask("Sampler number", int, 1)
    if not 1 <= choice <= len(names):
        raise ValueError(f"Sampler number must be between 1 and {len(names)}.")
    p["sampler"] = names[choice - 1]
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "input.xlsx"
    results = analyse_all(read_boreholes(path), p)
    applied_tensile_load = ask_applied_tensile_load()
    report(results, p, str(path), applied_tensile_load)
    report_uplift_check(results, p, applied_tensile_load)

if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        sys.exit(f"ERROR: {exc}")
