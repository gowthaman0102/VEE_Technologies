"""Durable company calendar and processing outbox. Existing article IDs remain intact."""

from alembic import op

revision = "c27c18ef4201"
down_revision = "b48d3c57f0a1"


def upgrade():
    op.execute("""CREATE TABLE ingestion_days (
        company_id integer REFERENCES companies ON DELETE CASCADE,
        source_key varchar(150), day date, start_at timestamptz NOT NULL,
        end_at timestamptz NOT NULL, target timestamptz NOT NULL,
        status varchar(32) NOT NULL DEFAULT 'pending',
        attempts integer NOT NULL DEFAULT 0, pages integer NOT NULL DEFAULT 0,
        discovered integer NOT NULL DEFAULT 0, inserted integer NOT NULL DEFAULT 0,
        duplicates integer NOT NULL DEFAULT 0, rejected integer NOT NULL DEFAULT 0,
        tried timestamptz, fetched timestamptz, completed timestamptz,
        retry_at timestamptz, token varchar(32), reason varchar(80),
        cursor jsonb, updated_at timestamptz NOT NULL DEFAULT now(),
        PRIMARY KEY(company_id, source_key, day),
        CHECK(start_at < end_at AND target BETWEEN start_at AND end_at))""")
    op.execute(
        "CREATE INDEX ingestion_due ON ingestion_days(company_id,source_key,status,retry_at,day)"
    )
    op.execute("""CREATE TABLE recovery_processing (
        article_id integer PRIMARY KEY REFERENCES articles ON DELETE CASCADE,
        company_id integer NOT NULL REFERENCES companies ON DELETE CASCADE,
        day date NOT NULL, attempts integer NOT NULL DEFAULT 0,
        next_attempt timestamptz NOT NULL DEFAULT now(), finished timestamptz)""")
    op.execute(
        "CREATE INDEX recovery_due ON recovery_processing(company_id,next_attempt) WHERE finished IS NULL"
    )
    op.execute(
        "ALTER TABLE ingestion_checkpoints ADD COLUMN calendar_start date, ADD COLUMN calendar_zone text, ADD COLUMN query_hash text"
    )
    op.execute("""CREATE UNIQUE INDEX uq_articles_company_source_external ON articles
        (company_id,source_name,external_id) WHERE external_id IS NOT NULL""")
    op.execute(
        "CREATE UNIQUE INDEX uq_unscoped_source_external ON articles(source_name,external_id) WHERE company_id IS NULL AND external_id IS NOT NULL"
    )
    op.drop_index("uq_articles_source_external_id", table_name="articles")
    op.execute("CREATE INDEX ix_company_canonical ON articles(company_id,md5(canonical_url))")


def downgrade():
    # Refuse rollback if it would require deleting valid cross-company associations.
    op.execute(
        "CREATE UNIQUE INDEX uq_articles_source_external_id ON articles(source_name,external_id) WHERE external_id IS NOT NULL"
    )
    for index in (
        "uq_articles_company_source_external",
        "uq_unscoped_source_external",
        "ix_company_canonical",
    ):
        op.drop_index(index, table_name="articles")
    op.execute(
        "ALTER TABLE ingestion_checkpoints DROP COLUMN calendar_start, DROP COLUMN calendar_zone, DROP COLUMN query_hash"
    )
    op.drop_table("recovery_processing")
    op.drop_table("ingestion_days")
