@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Preparing MetricTrap for Windows...
    python -m venv .venv
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -c "import numpy,fastapi,uvicorn,sqlalchemy,alembic,scipy,sklearn,matplotlib,reportlab,docx,openpyxl,jinja2" >nul 2>&1
if errorlevel 1 (
    echo Installing Python packages on the first launch...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" run.py
if errorlevel 1 goto failed
exit /b 0
:failed
echo Setup or launch failed. Check the error above and use Python 3.11 to 3.13.
echo First launch needs an internet connection to fetch the Python packages.
pause
exit /b 1
