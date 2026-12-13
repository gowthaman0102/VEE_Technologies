"""Distinguish work dispatched from provider and model execution."""

from alembic import op

revision = "e39472ab96df"
down_revision = "c27c18ef4201"


def upgrade():
    op.execute(
        """ALTER TABLE ingestion_days ADD COLUMN started_at timestamptz,
                ADD COLUMN requested_at timestamptz, ADD COLUMN requested_count integer NOT NULL DEFAULT 0"""
    )
    op.execute(
        """UPDATE ingestion_days SET requested_at=coalesce(fetched,tried),
                requested_count=greatest(1,pages) WHERE fetched IS NOT NULL OR reason IN
                ('network_error','rate_limited','invalid_feed','invalid_response','archive_access_denied')"""
    )
    op.execute(
        """ALTER TABLE recovery_processing ADD COLUMN stage varchar(32) NOT NULL DEFAULT 'pending',
                ADD COLUMN failure varchar(64), ADD COLUMN started_at timestamptz,
                ADD COLUMN dispatched_at timestamptz, ADD COLUMN failed_at timestamptz"""
    )
    op.execute(
        """UPDATE recovery_processing p SET stage=CASE WHEN a.extraction_status='skipped'
        THEN 'skipped' ELSE 'complete' END FROM articles a WHERE a.id=p.article_id AND p.finished IS NOT NULL"""
    )
    op.execute("""UPDATE recovery_processing SET stage='exhausted',failure='legacy_attempt_limit'
        WHERE attempts>=5 AND finished IS NULL""")


def downgrade():
    op.execute(
        "ALTER TABLE recovery_processing DROP COLUMN stage, DROP COLUMN failure, DROP COLUMN started_at, DROP COLUMN dispatched_at, DROP COLUMN failed_at"
    )
    op.execute(
        "ALTER TABLE ingestion_days DROP COLUMN started_at, DROP COLUMN requested_at, DROP COLUMN requested_count"
    )
