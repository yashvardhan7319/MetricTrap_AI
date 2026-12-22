from alembic import context

from metrictrap.config import default_db_path
from metrictrap.database.connection import create_sqlite_engine


def migrate(connection):
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()


connection = context.config.attributes.get("connection")
if connection is not None:
    migrate(connection)
else:
    path, engine = create_sqlite_engine(default_db_path())
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with engine.begin() as connection:
            connection.exec_driver_sql("PRAGMA journal_mode=WAL")
            migrate(connection)
    finally:
        engine.dispose()
