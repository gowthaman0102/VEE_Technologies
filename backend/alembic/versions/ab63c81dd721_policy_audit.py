"""Record policy changes and the thresholds used by new assessments."""

from alembic import op

revision = "ab63c81dd721"
down_revision = "f8934c268bed"


def upgrade():
    op.execute("ALTER TABLE risk_assessments ADD COLUMN policy_snapshot json")
    op.execute("""CREATE TABLE risk_policy_audit (
        id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        company_id integer NOT NULL REFERENCES companies(id),
        actor text NOT NULL,
        changed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
        previous_policy jsonb NOT NULL, new_policy jsonb NOT NULL)""")
    op.execute("CREATE INDEX policy_history ON risk_policy_audit(company_id,changed_at)")


def downgrade():
    # Only a clean rehearsal is reversible without losing audit information.
    op.execute("""DO $$ BEGIN
        IF EXISTS (SELECT FROM risk_policy_audit) OR
            EXISTS (SELECT FROM risk_assessments WHERE policy_snapshot IS NOT NULL)
        THEN RAISE EXCEPTION 'Export and preserve policy history before rollback';
        END IF;
    END $$""")
    op.drop_table("risk_policy_audit")
    op.execute("ALTER TABLE risk_assessments DROP COLUMN policy_snapshot")
