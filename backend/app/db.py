"""Base declarativa, motor y fábrica de sesiones de SQLAlchemy, compartidos por la API y el ETL."""
from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Nombres de restricciones estables para que Alembic genere migraciones predecibles.
CONVENCION_NOMBRES = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=CONVENCION_NOMBRES)


def crear_motor(url: str):
    # Neon suspende el cómputo tras 5 min y corta conexiones: se verifica cada una antes de usarla,
    # se recicla antes de la suspensión y se acota la espera del arranque en frío.
    return create_engine(url, pool_pre_ping=True, pool_recycle=240, connect_args={"connect_timeout": 15})


def crear_fabrica_sesiones(motor):
    return sessionmaker(bind=motor, expire_on_commit=False)
