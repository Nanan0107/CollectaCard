"""CARTAS.actualizada_en: fecha del último cambio de datos aplicado por el ETL (registro de cambios v1.2).

Revision ID: c3a7e1f04b52
Revises: 9770dce9f385
Create Date: 2026-11-20 09:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'c3a7e1f04b52'
down_revision: Union[str, Sequence[str], None] = '9770dce9f385'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # El server_default rellena las filas existentes con la fecha de la migración.
    op.add_column('cartas', sa.Column('actualizada_en', sa.DateTime(timezone=True),
                                      server_default=sa.text('now()'), nullable=False))


def downgrade() -> None:
    op.drop_column('cartas', 'actualizada_en')
