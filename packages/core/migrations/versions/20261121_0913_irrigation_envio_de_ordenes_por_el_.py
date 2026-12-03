"""irrigation: envío de órdenes por el ingestor

Revision ID: c30c228e05ba
Revises: a97f767f49e9
Create Date: 2026-11-21 09:13:50.402820
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = 'c30c228e05ba'
down_revision: str | None = 'a97f767f49e9'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "irrigation_commands", sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True)
    )
    # Alembic no compara los CHECK: este se agregó a mano.
    op.create_check_constraint(
        "ck_irrigation_commands_sent_at", "irrigation_commands", "sent_at >= issued_at"
    )
    op.create_index(
        "ix_irrigation_commands_unsent",
        "irrigation_commands",
        ["issued_at"],
        unique=False,
        postgresql_where=sa.text("sent_at IS NULL"),
        sqlite_where=sa.text("sent_at IS NULL"),
    )


def downgrade() -> None:
    op.drop_index(
        "ix_irrigation_commands_unsent",
        table_name="irrigation_commands",
        postgresql_where=sa.text("sent_at IS NULL"),
        sqlite_where=sa.text("sent_at IS NULL"),
    )
    op.drop_constraint("ck_irrigation_commands_sent_at", "irrigation_commands", type_="check")
    op.drop_column("irrigation_commands", "sent_at")
