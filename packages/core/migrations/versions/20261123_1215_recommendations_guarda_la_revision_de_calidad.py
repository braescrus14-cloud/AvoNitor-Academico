"""recommendations guarda la revisión de calidad de la lectura

Agrega `recommendations.quality`: la revisión del detector `quality` (ADR 0013) hecha con la
misma serie de cada recomendación. Con una falla de la sonda del suelo el riego automático no
arranca. No crea tablas: no hace falta activar RLS.

Revision ID: 7c1d2e3f4a5b
Revises: da44e57645cb
Create Date: 2026-11-23 12:15:00
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '7c1d2e3f4a5b'
down_revision: str | None = 'da44e57645cb'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('recommendations', sa.Column('quality', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=True))


def downgrade() -> None:
    op.drop_column('recommendations', 'quality')
