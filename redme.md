To install, run: pip install -r requirements.txt
To update, run: python.exe -m pip install --upgrade pip

In each BH worksheet, choose `m` or `ft` from the `Unit Selection` dropdown in cell E2. This unit applies to both `Depth` and `Layer_Thickness`; values entered in feet are converted to meters for analysis. Enter pile length in meters when prompted by the program.

The program prints one consolidated table per borehole and creates a mixed-orientation A4 engineering PDF in the project-root `output/` directory. Reports use the filename format `pile_foundation_spt_YYMMDD_HHMMSS.pdf`; existing reports are not overwritten. The PDF includes borehole-specific consolidated analysis tables for Bored and Driven Precast piles, with SPT field/corrected N-values, soil class, unit resistances, and capacity results; it also includes project and design inputs, pile comparison, assumptions, and an uplift check when an applied tensile load is entered.

Run the application with the workbook path as an optional argument, for example `python main.py data/input.xlsx`. The generated PDF path is printed after the report is saved.

for test : .\venv\Scripts\python.exe -m unittest discover -s tests -v