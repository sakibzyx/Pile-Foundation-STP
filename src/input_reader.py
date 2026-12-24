"""
Input reader module.
Read BH* worksheets from the input.xlsx file.
"""

import re
from pathlib import Path
from openpyxl import load_workbook
import pandas as pd

COLUMNS = ["Depth", "Layer_Thickness", "Soil_Type", "Field_SPT"]
UNIT_HEADER = "Unit Selection"
FEET_TO_METERS = 0.3048

def read_boreholes(path: str | Path) -> dict[str, pd.DataFrame]:
    """Return for every worksheet named BH<number>."""
    if not Path(path).is_file():
        raise FileNotFoundError(f"Excel file not found: {path}")
    formula_book = load_workbook(path, data_only=False, read_only=True)
    try:
        with pd.ExcelFile(path) as book:
            names = [s for s in book.sheet_names if re.fullmatch(r"(?i)\s*BH\s*\d+\s*", s)]
            if not names:
                raise ValueError("No borehole worksheets (BH1, BH2, ...) found.")
            sheets = {}
            for name in names:
                df = book.parse(name)
                df.columns = [str(c).strip() for c in df.columns]
                ws = formula_book[name]
                headers = [str(cell.value).strip() if cell.value is not None else ""
                           for cell in ws[1]]
                unit = "m"
                if UNIT_HEADER in headers:
                    unit_cell = ws.cell(row=2, column=headers.index(UNIT_HEADER) + 1)
                    unit = str(unit_cell.value or "").strip().lower()
                    if unit not in {"m", "ft"}:
                        raise ValueError(
                            f"{name}: Unit Selection must be 'm' or 'ft' "
                            f"(found {unit or 'blank'!r})."
                        )
                if "Depth" in headers and "Layer_Thickness" in headers:
                    depth_col = headers.index("Depth") + 1
                    thickness_col = headers.index("Layer_Thickness") + 1
                    depths = pd.to_numeric(df["Depth"], errors="coerce")
                    formula_cells = ws.iter_rows(
                        min_row=2, max_row=ws.max_row,
                        min_col=thickness_col, max_col=thickness_col
                    )
                    for index, (cell,) in enumerate(formula_cells):
                        if not (isinstance(cell.value, str) and cell.value.startswith("=")):
                            continue
                        if index >= len(df):
                            continue
                        depth = depths.iloc[index]
                        previous = depths.iloc[index - 1] if index else 0
                        df.iloc[index, thickness_col - 1] = (
                            depth - (previous if pd.notna(previous) else 0)
                            if pd.notna(depth) else None
                        )
                if unit == "ft":
                    for column in ("Depth", "Layer_Thickness"):
                        df[column] = pd.to_numeric(df[column], errors="coerce") * FEET_TO_METERS
                df = df.dropna(how="all")
                sheets[name.strip()] = df.reset_index(drop=True)
    finally:
        formula_book.close()
    return sheets

