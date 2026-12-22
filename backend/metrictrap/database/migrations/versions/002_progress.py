"""Record lifecycle transitions atomically with their parent run."""

from alembic import op
import sqlalchemy as sa

revision = "002_progress"
down_revision = "001_runs"


def upgrade():
    op.create_table(
        "job_events",
        sa.Column("sequence", sa.Integer(), primary_key=True),
        sa.Column("run_id", sa.String(), sa.ForeignKey("runs.id"), nullable=False),
        sa.Column("recorded", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("stage", sa.String(), nullable=False),
        sa.Column("error", sa.Text()),
    )
    op.create_index("job_events_run", "job_events", ["run_id", "sequence"])
    # Earlier databases kept only the latest stage. Preserve exactly that observation.
    op.execute("""INSERT INTO job_events(run_id,recorded,status,stage,error)
                  SELECT id,coalesce(finished,started,created),status,stage,error FROM runs""")
    op.execute("""CREATE TRIGGER record_submission AFTER INSERT ON runs BEGIN
        INSERT INTO job_events(run_id,recorded,status,stage,error)
        VALUES (NEW.id, NEW.created, NEW.status, NEW.stage, NEW.error);
    END""")
    op.execute("""CREATE TRIGGER record_progress AFTER UPDATE OF status,stage,error ON runs
        WHEN NEW.stage IS NOT OLD.stage OR NEW.status IS NOT OLD.status OR NEW.error IS NOT OLD.error
        BEGIN
            INSERT INTO job_events(run_id,recorded,status,stage,error)
            VALUES (NEW.id, strftime('%Y-%m-%dT%H:%M:%fZ','now'), NEW.status, NEW.stage, NEW.error);
        END""")


def downgrade():
    op.execute("DROP TRIGGER record_progress")
    op.execute("DROP TRIGGER record_submission")
    op.drop_table("job_events")
