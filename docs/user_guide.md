# User Guide & Reproducibility Commands

## Setup (Windows PowerShell)
```powershell
cd D:\Personal_Projects\MT_AI\MetricTrap
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
```

## Launch Application
Double-click `Start_MetricTrap.bat` or run:
```powershell
.\.venv\Scripts\python.exe run.py
```
Open `http://127.0.0.1:8765/` for the 14-page dashboard and `http://127.0.0.1:8765/docs` for Swagger API docs.

## Testing & Verification
```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe scripts\reproduce_experiment.py
.\.venv\Scripts\python.exe scripts\evaluate.py
npm --prefix frontend run build
```
