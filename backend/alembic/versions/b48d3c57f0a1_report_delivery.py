"""Reserve each company report batch before SMTP submission."""
from alembic import op
import sqlalchemy as sa

revision = "b48d3c57f0a1"
down_revision = "f3c9a21d4b80"


def upgrade():
    op.create_table(
        "report_deliveries",
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("batch_id", sa.String(50), primary_key=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade():
    op.drop_table("report_deliveries")
