"""Separate previously collected work from archive discoveries."""

from alembic import op

revision = "f8934c268bed"
down_revision = "e39472ab96df"


def upgrade():
    op.execute("ALTER TABLE recovery_processing ADD COLUMN archive boolean NOT NULL DEFAULT true")


def downgrade():
    # Remove only derived scheduling entries. Source articles and intelligence remain intact.
    op.execute("DELETE FROM recovery_processing WHERE NOT archive")
    op.execute("ALTER TABLE recovery_processing DROP COLUMN archive")
