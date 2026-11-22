"""Esquema inicial: las 7 tablas del modelo de datos del DAS v1.1 (sección 4).

Revision ID: 948c58dc674d
Revises: 
Create Date: 2026-11-18 23:19:29.557650

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

VARIANTES = ('normal', 'holofoil', 'reverseHolofoil', '1stEditionHolofoil', '1stEditionNormal')
# El tipo se crea una sola vez y lo comparten historico_precios y coleccion_items.
TIPO_VARIANTE = postgresql.ENUM(*VARIANTES, name='variante', create_type=False)

# revision identifiers, used by Alembic.
revision: str = '948c58dc674d'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # pg_trgm: índice trigram para la búsqueda por nombre (RF-01). Disponible en Neon.
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    postgresql.ENUM(*VARIANTES, name='variante').create(op.get_bind(), checkfirst=True)

    op.create_table('ejecuciones_etl',
    sa.Column('id_ejecucion', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('inicio', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('fin', postgresql.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('estado', sa.String(length=10), server_default=sa.text("'en_curso'"), nullable=False),
    sa.Column('ultima_pagina', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('procesadas', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('insertadas', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('omitidas', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('fallidas', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('mensaje_error', sa.Text(), nullable=True),
    sa.CheckConstraint("estado IN ('en_curso', 'exitosa', 'fallida')", name=op.f('ck_ejecuciones_etl_estado_valido')),
    sa.CheckConstraint('ultima_pagina >= 0 AND procesadas >= 0 AND insertadas >= 0 AND omitidas >= 0 AND fallidas >= 0', name=op.f('ck_ejecuciones_etl_metricas_no_negativas')),
    sa.PrimaryKeyConstraint('id_ejecucion', name=op.f('pk_ejecuciones_etl'))
    )
    op.create_table('expansiones',
    sa.Column('id_expansion', sa.String(length=20), nullable=False),
    sa.Column('nombre', sa.String(length=80), nullable=False),
    sa.Column('serie', sa.String(length=80), nullable=False),
    sa.Column('total_impreso', sa.SmallInteger(), nullable=True),
    sa.Column('fecha_lanzamiento', sa.Date(), nullable=True),
    sa.PrimaryKeyConstraint('id_expansion', name=op.f('pk_expansiones'))
    )
    op.create_table('usuarios',
    sa.Column('id_usuario', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('nombre', sa.String(length=40), nullable=False),
    sa.Column('correo', sa.String(length=254), nullable=False),
    sa.Column('password_hash', sa.Text(), nullable=False),
    sa.Column('intentos_fallidos', sa.SmallInteger(), server_default=sa.text('0'), nullable=False),
    sa.Column('bloqueado_hasta', postgresql.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('creado_en', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('char_length(nombre) BETWEEN 2 AND 40', name=op.f('ck_usuarios_nombre_longitud')),
    sa.CheckConstraint('intentos_fallidos >= 0', name=op.f('ck_usuarios_intentos_no_negativos')),
    sa.PrimaryKeyConstraint('id_usuario', name=op.f('pk_usuarios'))
    )
    op.create_index('uq_usuarios_correo_lower', 'usuarios', [sa.literal_column('lower(correo)')], unique=True)
    op.create_table('cartas',
    sa.Column('id_carta', sa.String(length=40), nullable=False),
    sa.Column('id_expansion', sa.String(length=20), nullable=False),
    sa.Column('numero', sa.String(length=10), nullable=False),
    sa.Column('nombre', sa.String(length=120), nullable=False),
    sa.Column('nombre_busqueda', sa.String(length=120), nullable=False),
    sa.Column('supertipo', sa.String(length=20), nullable=False),
    sa.Column('subtipos', postgresql.ARRAY(sa.Text()), nullable=True),
    sa.Column('rareza', sa.String(length=40), nullable=True),
    sa.Column('url_imagen_peq', sa.Text(), nullable=True),
    sa.Column('url_imagen_gde', sa.Text(), nullable=True),
    sa.Column('activa', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.ForeignKeyConstraint(['id_expansion'], ['expansiones.id_expansion'], name=op.f('fk_cartas_id_expansion_expansiones'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id_carta', name=op.f('pk_cartas')),
    sa.UniqueConstraint('id_expansion', 'numero', name=op.f('uq_cartas_id_expansion_numero'))
    )
    op.create_index('ix_cartas_nombre_busqueda_trgm', 'cartas', ['nombre_busqueda'], unique=False, postgresql_using='gin', postgresql_ops={'nombre_busqueda': 'gin_trgm_ops'})
    op.create_table('sesiones',
    sa.Column('id_sesion', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('id_usuario', sa.BigInteger(), nullable=False),
    sa.Column('token_hash', sa.CHAR(length=64), nullable=False),
    sa.Column('csrf_hash', sa.CHAR(length=64), nullable=False),
    sa.Column('creada_en', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('ultimo_uso', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('revocada_en', postgresql.TIMESTAMP(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['id_usuario'], ['usuarios.id_usuario'], name=op.f('fk_sesiones_id_usuario_usuarios'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id_sesion', name=op.f('pk_sesiones')),
    sa.UniqueConstraint('token_hash', name=op.f('uq_sesiones_token_hash'))
    )
    op.create_index(op.f('ix_sesiones_id_usuario'), 'sesiones', ['id_usuario'], unique=False)
    op.create_table('coleccion_items',
    sa.Column('id_usuario', sa.BigInteger(), nullable=False),
    sa.Column('id_carta', sa.String(length=40), nullable=False),
    sa.Column('variante', TIPO_VARIANTE, nullable=False),
    sa.Column('cantidad', sa.Integer(), nullable=False),
    sa.Column('agregado_en', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('actualizado_en', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('cantidad BETWEEN 1 AND 999', name=op.f('ck_coleccion_items_cantidad_rango')),
    sa.ForeignKeyConstraint(['id_carta'], ['cartas.id_carta'], name=op.f('fk_coleccion_items_id_carta_cartas'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['id_usuario'], ['usuarios.id_usuario'], name=op.f('fk_coleccion_items_id_usuario_usuarios'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id_usuario', 'id_carta', 'variante', name=op.f('pk_coleccion_items'))
    )
    op.create_index(op.f('ix_coleccion_items_id_carta'), 'coleccion_items', ['id_carta'], unique=False)
    op.create_table('historico_precios',
    sa.Column('id_precio', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('id_carta', sa.String(length=40), nullable=False),
    sa.Column('variante', TIPO_VARIANTE, nullable=False),
    sa.Column('fuente', sa.String(length=20), nullable=False),
    sa.Column('precio_mercado', sa.Numeric(precision=10, scale=2), nullable=False),
    sa.Column('precio_bajo', sa.Numeric(precision=10, scale=2), nullable=True),
    sa.Column('precio_alto', sa.Numeric(precision=10, scale=2), nullable=True),
    sa.Column('moneda', sa.CHAR(length=3), server_default=sa.text("'USD'"), nullable=False),
    sa.Column('fecha_fuente', sa.Date(), nullable=False),
    sa.Column('capturado_en', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id_ejecucion', sa.BigInteger(), nullable=False),
    sa.CheckConstraint("moneda = 'USD'", name=op.f('ck_historico_precios_moneda_usd')),
    sa.CheckConstraint('precio_mercado > 0', name=op.f('ck_historico_precios_precio_mercado_positivo')),
    sa.ForeignKeyConstraint(['id_carta'], ['cartas.id_carta'], name=op.f('fk_historico_precios_id_carta_cartas'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['id_ejecucion'], ['ejecuciones_etl.id_ejecucion'], name=op.f('fk_historico_precios_id_ejecucion_ejecuciones_etl'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id_precio', name=op.f('pk_historico_precios')),
    sa.UniqueConstraint('id_carta', 'variante', 'fuente', 'fecha_fuente', name=op.f('uq_historico_precios_id_carta_variante_fuente_fecha_fuente'))
    )


def downgrade() -> None:
    op.drop_table('historico_precios')
    op.drop_index(op.f('ix_coleccion_items_id_carta'), table_name='coleccion_items')
    op.drop_table('coleccion_items')
    op.drop_index(op.f('ix_sesiones_id_usuario'), table_name='sesiones')
    op.drop_table('sesiones')
    op.drop_index('ix_cartas_nombre_busqueda_trgm', table_name='cartas', postgresql_using='gin', postgresql_ops={'nombre_busqueda': 'gin_trgm_ops'})
    op.drop_table('cartas')
    op.drop_index('uq_usuarios_correo_lower', table_name='usuarios')
    op.drop_table('usuarios')
    op.drop_table('expansiones')
    op.drop_table('ejecuciones_etl')
    postgresql.ENUM(name='variante').drop(op.get_bind(), checkfirst=True)
    # La extensión pg_trgm se deja instalada: puede usarla otra base del mismo servidor.
