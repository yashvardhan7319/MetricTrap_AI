"""SQLite engine creation and Alembic migration runner."""
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import URL, create_engine
from sqlalchemy.pool import NullPool

MIGRATIONS_DIR = Path(__file__).with_name("migrations")


def create_sqlite_engine(path: Path):
    resolved = Path(path).resolve()
    return resolved, create_engine(URL.create("sqlite", database=str(resolved)), poolclass=NullPool)


def run_migrations(engine, db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS_DIR))
    with engine.begin() as conn:
        conn.exec_driver_sql("PRAGMA journal_mode=WAL")
        config.attributes["connection"] = conn
        command.upgrade(config, "head")
