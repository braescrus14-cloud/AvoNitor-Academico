"""weather: et0 horaria

Revision ID: 7fa4a41dc0b8
Revises: 5de419ac2ab9
Create Date: 2026-11-19 18:48:09.053258
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = '7fa4a41dc0b8'
down_revision: str | None = '5de419ac2ab9'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "weather_records", sa.Column("et0_mm", sa.Numeric(precision=6, scale=2), nullable=True)
    )
    # Alembic no compara los CHECK: este se agregó a mano.
    op.create_check_constraint("ck_weather_records_et0", "weather_records", "et0_mm >= 0")


def downgrade() -> None:
    op.drop_constraint("ck_weather_records_et0", "weather_records", type_="check")
    op.drop_column("weather_records", "et0_mm")
