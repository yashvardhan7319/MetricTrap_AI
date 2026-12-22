"""SQLAlchemy Core table metadata mirroring Alembic migration 001_runs."""
import sqlalchemy as sa

metadata = sa.MetaData()

runs_table = sa.Table(
    "runs",
    metadata,
    sa.Column("id", sa.String, primary_key=True),
    sa.Column("name", sa.String, nullable=False),
    sa.Column("status", sa.String, nullable=False),
    sa.Column("stage", sa.String, nullable=False),
    sa.Column("created", sa.String, nullable=False),
    sa.Column("started", sa.String),
    sa.Column("finished", sa.String),
    sa.Column("error", sa.String),
    sa.Column("configuration", sa.Text, nullable=False),
    sa.Column("report", sa.Text),
    sa.Column("models", sa.Text),
    sa.CheckConstraint(
        "status IN ('queued','running','cancelling','cancelled','completed','failed','interrupted')"
    ),
    sa.CheckConstraint("(status = 'completed') = (report IS NOT NULL)"),
    sa.CheckConstraint("(report IS NULL) = (models IS NULL)"),
)
