"""Crea (o restablece) la cuenta de demostración y le agrega algunas cartas del catálogo.

    python -m scripts.crear_usuario_demo [--correo demo@collectacard.test] [--contrasena demo1234]

Usa DATABASE_URL. Es idempotente: si la cuenta existe, restablece la contraseña y el bloqueo, y solo
agrega a la colección las cartas que falten.
"""
import argparse
import logging
import sys

from sqlalchemy import select

from app.config import url_bd
from app.db import crear_fabrica_sesiones, crear_motor
from app.modelos import ColeccionItem, HistoricoPrecio
from app.repositorios import usuarios as repo_usuarios
from app.servicios.autenticacion import hasher

log = logging.getLogger(__name__)

# (carta, variante, cantidad): se agregan solo las que existan en el catálogo cargado por el ETL.
COLECCION_DEMO = [
    ("base1-4", "holofoil", 1),
    ("sv03.5-006", "holofoil", 2),
    ("sv03.5-025", "normal", 3),
    ("swsh7-215", "holofoil", 1),
    ("sv08-238", "holofoil", 1),
]


def main(argv=None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--nombre", default="Jafeth")
    p.add_argument("--correo", default="demo@collectacard.test")
    p.add_argument("--contrasena", default="demo1234")
    args = p.parse_args(argv)

    fabrica = crear_fabrica_sesiones(crear_motor(url_bd()))
    with fabrica() as s, s.begin():
        usuario = repo_usuarios.por_correo(s, args.correo)
        if usuario is None:
            usuario = repo_usuarios.crear(s, args.nombre, args.correo, hasher.hash(args.contrasena))
            log.info("Cuenta creada: %s", args.correo)
        else:
            usuario.password_hash = hasher.hash(args.contrasena)
            repo_usuarios.registrar_exito(usuario)
            log.info("Cuenta restablecida: %s", args.correo)

        agregadas = 0
        for id_carta, variante, cantidad in COLECCION_DEMO:
            con_precio = s.scalar(select(HistoricoPrecio.id_precio).where(
                HistoricoPrecio.id_carta == id_carta, HistoricoPrecio.variante == variante).limit(1))
            if con_precio and s.get(ColeccionItem, (usuario.id_usuario, id_carta, variante)) is None:
                s.add(ColeccionItem(id_usuario=usuario.id_usuario, id_carta=id_carta, variante=variante, cantidad=cantidad))
                agregadas += 1
        log.info("Cartas agregadas a la colección: %d", agregadas)
    return 0


if __name__ == "__main__":
    sys.exit(main())
