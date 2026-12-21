"""Initial local experiment history."""
from alembic import op
import sqlalchemy as sa

revision = "001_runs"
down_revision = None


def upgrade():
    op.create_table(
        "runs",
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
        sa.CheckConstraint("status IN ('queued','running','cancelling','cancelled','completed','failed','interrupted')"),
        sa.CheckConstraint("(status = 'completed') = (report IS NOT NULL)"),
        sa.CheckConstraint("(report IS NULL) = (models IS NULL)"),
    )
    op.create_index("runs_queue", "runs", ["status", "created"])


def downgrade():
    op.drop_table("runs")

