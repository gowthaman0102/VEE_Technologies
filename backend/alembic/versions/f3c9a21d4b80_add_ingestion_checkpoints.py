"""add ingestion checkpoints table

Revision ID: f3c9a21d4b80
Revises: 8883052ec047
Create Date: 2026-12-02 19:15:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f3c9a21d4b80"
down_revision: Union[str, Sequence[str], None] = "8883052ec047"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create ingestion_checkpoints table."""
    op.create_table(
        "ingestion_checkpoints",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("company_id", sa.Integer(), nullable=False),
        sa.Column("source_key", sa.String(length=150), nullable=False),
        sa.Column("covered_through", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_success_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("backfill_floor", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "status",
            sa.String(length=30),
            server_default="pending",
            nullable=False,
        ),
        sa.Column("target_through", sa.DateTime(timezone=True), nullable=True),
        sa.Column("windows_total", sa.Integer(), server_default="0", nullable=False),
        sa.Column("windows_done", sa.Integer(), server_default="0", nullable=False),
        sa.Column("pending_windows", sa.JSON(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "company_id",
            "source_key",
            name="uq_ingestion_checkpoints_company_source",
        ),
    )
    op.create_index(
        op.f("ix_ingestion_checkpoints_company_id"),
        "ingestion_checkpoints",
        ["company_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_ingestion_checkpoints_source_key"),
        "ingestion_checkpoints",
        ["source_key"],
        unique=False,
    )
    op.create_index(
        op.f("ix_ingestion_checkpoints_status"),
        "ingestion_checkpoints",
        ["status"],
        unique=False,
    )


def downgrade() -> None:
    """Drop ingestion_checkpoints table."""
    op.drop_index(op.f("ix_ingestion_checkpoints_status"), table_name="ingestion_checkpoints")
    op.drop_index(op.f("ix_ingestion_checkpoints_source_key"), table_name="ingestion_checkpoints")
    op.drop_index(op.f("ix_ingestion_checkpoints_company_id"), table_name="ingestion_checkpoints")
    op.drop_table("ingestion_checkpoints")
