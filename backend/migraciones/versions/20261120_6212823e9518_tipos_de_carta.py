"""CARTAS.tipos: tipos de energía de la carta (Fire, Water...), para los chips y el filtro por tipo de la interfaz (RF-04, RF-05).

Revision ID: 6212823e9518
Revises: c3a7e1f04b52
Create Date: 2026-11-20 23:15:37.648720

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '6212823e9518'
down_revision: Union[str, Sequence[str], None] = 'c3a7e1f04b52'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('cartas', sa.Column('tipos', postgresql.ARRAY(sa.Text()), nullable=True))


def downgrade() -> None:
    op.drop_column('cartas', 'tipos')
