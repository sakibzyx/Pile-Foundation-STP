"""Terminal module."""

from rich.console import Console
from tabulate import tabulate

from .pdf_report import write_pdf_report
from .uplift_check import uplift_check

CONSOLIDATED_HEADERS = [
    "Depth (ft)",
    "Depth (m)",
    "Field N Value",
    "N60",
    "N60 Average",
    "Soil Class",
    "Unit Skin Friction (f_s) (kPa)",
    "Unit End Bearing (f_b) (kPa)",
    "Skin Friction (Q_s) (kN)",
    "End Bearing (Q_b) (kN)",
    "Ultimate Pile Capacity (Q_ult) (kN)",
    "Allowable Axial Load (Q_allow) (kN)",
]
DESIGN_LENGTH_HEADERS = [
    "Borehole",
    "Bored Pile Allowable Axial Load (kN)",
    "Driven Precast Pile Allowable Axial Load (kN)",
]
METERS_TO_FEET = 1 / 0.3048


def table(rows, headers) -> str:
    return tabulate(rows, headers, tablefmt="github", floatfmt=".2f")


def _format_number(value) -> str:
    if value is None or value == "":
        return ""
    return f"{value:.2f}"


def _consolidated_rows(result: dict) -> list[list[str]]:
    df = result["data"]
    rows = []

    for pile, label in (("Bored", "Bored Pile"), ("Driven", "Driven Precast Pile")):
        rows.append([label] + [""] * (len(CONSOLIDATED_HEADERS) - 1))
        for _, row in df.iterrows():
            trial_result = result["depth_results"][float(row["Depth"])]
            pile_result = trial_result[pile]
            layer = next(
                (
                    item for item in pile_result["layers"]
                    if item["Top"] - 1e-6 <= row["Top"] < item["Bottom"] - 1e-6
                ),
                None,
            )
            rows.append([
                _format_number(row["Depth"] * METERS_TO_FEET),
                _format_number(row["Depth"]),
                _format_number(row["Field_SPT"]),
                _format_number(row["N60"]),
                _format_number(layer["N_avg"]) if layer else "",
                str(row["Class"]),
                _format_number(layer["fs"]) if layer else "",
                _format_number(pile_result["fb"]),
                _format_number(pile_result["Qs"]),
                _format_number(pile_result["Qb"]),
                _format_number(pile_result["Qult"]),
                _format_number(pile_result["Qallow"]),
            ])
    return rows


def _design_length_rows(results: list[dict]) -> list[list[str]]:
    return [
        [
            result["name"],
            _format_number(result["piles"]["Bored"]["Qallow"]),
            _format_number(result["piles"]["Driven"]["Qallow"]),
        ]
        for result in results
    ]


def report(
    results: list[dict],
    p: dict,
    source: str,
    applied_tensile_load: float | None = None,
) -> None:
    console = Console(width=320)
    say = lambda text="": console.print(
        text, markup=False, highlight=False, soft_wrap=True
    )
    diameter, length = p["diameter"], p["length"]
    console.rule("PILE FOUNDATION ANALYSIS")
    say(table([
        *[(key, str(value)) for key, value in p.items()],
        ("boreholes", len(results)),
        ("soil layers", sum(len(result["data"]) for result in results)),
        ("input", source),
    ], ["Project item", "Value (m, kg/m3, mm)"]))

    for result in results:
        console.rule(result["name"])
        say(table(_consolidated_rows(result), CONSOLIDATED_HEADERS))
        say(
            "\nN60 Average is calculated over the pile shaft; f_s uses this average "
            "with the soil-type coefficients for each shaft layer. "
            "Each row treats its depth as the trial pile-tip length; capacity values "
            "are calculated at that depth."
        )
        dc = (
            f"{result['dc']:.2f} m"
            if result["dc"] is not None
            else "not applicable (tip not in sand)"
        )
        say(
            f"Shaft N60 avg = {result['n_avg']:.2f}; tip N60 = {result['n_tip']:.2f} "
            f"({result['tip_soil']}); Dc = {dc}; L used in L/D = "
            f"{result['l_eff']:.2f} m (D = {diameter:.3f} m, L = {length:.2f} m)"
        )
        best = max(
            result["piles"],
            key=lambda key: result["piles"][key]["Qallow"],
        )
        console.print(f"Higher allowable compression: {best}", style="bold green")
        for note in result["notes"]:
            console.print(f"WARNING: {note}", style="bold yellow", markup=False)

    console.rule(f"ALLOWABLE AXIAL LOAD AT DESIGN PILE LENGTH (L = {length:.2f} m)")
    say(table(_design_length_rows(results), DESIGN_LENGTH_HEADERS))
    pdf_path = write_pdf_report(
        results, p, source, applied_tensile_load=applied_tensile_load
    )
    console.rule("Assumptions and limitations")
    say(
        "See the generated PDF report for the calculation basis, assumptions, "
        "and limitations."
    )
    say(f"PDF report saved: {pdf_path}")


def report_uplift_check(
    results: list[dict],
    p: dict,
    applied_tensile_load: float | None,
) -> None:
    line = "=" * 50
    print(line)
    print("UPLIFT CAPACITY CHECK".center(50))
    print(line)
    if applied_tensile_load is None:
        print(f"{'Uplift Verification':<27}: NOT PERFORMED")
        print(f"{'Reason':<27}: Applied Tensile Load not provided.")
        print(line)
        return
    for result in results:
        pile_result = result["piles"]["Driven"]
        status = uplift_check(
            applied_tensile_load,
            pile_result["UpliftAllowable"],
        )
        if len(results) > 1:
            print(f"{'Borehole':<27}: {result['name']}")
        print(f"{'Applied Tensile Load':<27}: {applied_tensile_load:.2f} kN")
        print(
            f"{'Ultimate Uplift Capacity':<27}: "
            f"{pile_result['UpliftUltimate']:.2f} kN"
        )
        print(f"{'Factor of Safety':<27}: {p['fs']:.2f}")
        print(
            f"{'Allowable Uplift Capacity':<27}: "
            f"{pile_result['UpliftAllowable']:.2f} kN"
        )
        print("-" * 50)
        print(f"{'Uplift Verification':<27}: {status}")
        print(line)
