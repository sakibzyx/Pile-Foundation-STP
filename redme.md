To install, run: pip install -r requirements.txt
To update, run: python.exe -m pip install --upgrade pip

In each BH worksheet, choose `m` or `ft` from the `Unit Selection` dropdown in cell E2. This unit applies to both `Depth` and `Layer_Thickness`; values entered in feet are converted to meters for analysis. Enter pile length in meters when prompted by the program.

for test : .\venv\Scripts\python.exe -m unittest discover -s tests -v
