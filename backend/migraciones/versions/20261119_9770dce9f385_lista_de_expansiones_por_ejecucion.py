"""EJECUCIONES_ETL.expansiones: lista de lotes de la ejecución, para reanudar (ADR-006, fuente TCGdex).

Revision ID: 9770dce9f385
Revises: 948c58dc674d
Create Date: 2026-11-19 17:52:57.457574

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '9770dce9f385'
down_revision: Union[str, Sequence[str], None] = '948c58dc674d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('ejecuciones_etl', sa.Column('expansiones', postgresql.ARRAY(sa.Text()), nullable=True))
    op.create_index('uq_ejecuciones_etl_una_en_curso', 'ejecuciones_etl', ['estado'], unique=True,
                    postgresql_where=sa.text("estado = 'en_curso'"))


def downgrade() -> None:
    op.drop_index('uq_ejecuciones_etl_una_en_curso', table_name='ejecuciones_etl')
    op.drop_column('ejecuciones_etl', 'expansiones')
