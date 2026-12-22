@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Preparing MetricTrap for Windows...
    python -m venv .venv
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -c "from importlib.metadata import version; from pathlib import Path; import sys; import metrictrap; sys.exit(Path(metrictrap.__file__).resolve()!=Path('backend/metrictrap/__init__.py').resolve() or any(version(name)!=pin for name,pin in (line.split('==') for line in Path('requirements.txt').read_text().splitlines() if line.strip())))" >nul 2>&1
if errorlevel 1 (
    echo Installing Python packages for the current release...
    ".venv\Scripts\python.exe" -m pip install -e .
    if errorlevel 1 goto failed
)
if not exist "frontend\dist\index.html" (
    call npm --prefix frontend ci
    if errorlevel 1 goto failed
    call npm --prefix frontend run build
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" run.py
if errorlevel 1 goto failed
exit /b 0
:failed
echo Setup or launch failed. Check the error above and use Python 3.12 or 3.13 and Node 22+.
echo First launch needs an internet connection to fetch the Python packages.
pause
exit /b 1
