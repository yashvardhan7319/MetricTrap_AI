"""Verify local Python environment and required MetricTrap dependencies."""
import importlib
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ("numpy", "fastapi", "uvicorn", "sqlalchemy", "alembic", "pydantic")

if __name__ == "__main__":
    print(f"Python: {sys.version.split()[0]}")
    missing = []
    for pkg in REQUIRED:
        try:
            mod = importlib.import_module(pkg)
            print(f"  OK  {pkg} ({getattr(mod, '__version__', 'installed')})")
        except ImportError:
            missing.append(pkg)
            print(f"  MISSING  {pkg}")
    profiles = ROOT / "data" / "profiles" / "arrivals.json"
    print(f"  {'OK' if profiles.exists() else 'MISSING'}  {profiles.relative_to(ROOT)}")
    if missing:
        raise SystemExit(f"Install missing packages: pip install -r requirements.txt")
