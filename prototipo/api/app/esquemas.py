"""Esquemas Marshmallow: validan la entrada con las mismas reglas que el front (RNF-15)."""
import re

from marshmallow import Schema, ValidationError, fields, validate, validates, validates_schema

RANGOS = ("7", "30", "90", "todo")
ORDENES = ("nombre-asc", "nombre-desc", "precio-asc", "precio-desc", "lanzamiento-desc")
REGEX_NUMERO = re.compile(r"^\d{1,3}\s*/\s*\d{1,3}$")


class BusquedaSchema(Schema):
    """Parámetros de GET /api/cartas (RF-01, RF-02, RF-04)."""

    q = fields.String(load_default="", validate=validate.Length(max=60, error="La búsqueda admite como máximo 60 caracteres."))
    expansion = fields.String(load_default="")
    rareza = fields.String(load_default="")
    tipo = fields.String(load_default="")
    orden = fields.String(load_default="nombre-asc", validate=validate.OneOf(ORDENES, error="Orden no válido."))
    pagina = fields.Integer(load_default=1, validate=validate.Range(min=1, error="La página debe ser 1 o mayor."))

    @validates("q")
    def _sin_caracteres_peligrosos(self, valor, **_):
        if re.search(r"[<>{}]", valor):
            raise ValidationError("La búsqueda contiene caracteres no permitidos.")


class HistorialSchema(Schema):
    """Parámetros de GET /api/cartas/<id>/precios (RF-07, RF-13)."""

    variante = fields.String(load_default=None)
    rango = fields.String(load_default="30", validate=validate.OneOf(RANGOS, error="El rango debe ser 7, 30, 90 o todo."))


class LoginSchema(Schema):
    correo = fields.Email(required=True, error_messages={"invalid": "Escribe un correo válido."})
    contrasena = fields.String(required=True, validate=validate.Length(min=8, error="La contraseña debe tener al menos 8 caracteres."))


class RegistroSchema(Schema):
    nombre = fields.String(required=True, validate=validate.Length(min=2, max=40, error="El nombre debe tener entre 2 y 40 caracteres."))
    correo = fields.Email(required=True, validate=validate.Length(max=254), error_messages={"invalid": "Escribe un correo válido."})
    contrasena = fields.String(required=True, validate=validate.Length(min=8, max=128))
    confirmacion = fields.String(required=True)

    @validates("contrasena")
    def _letra_y_numero(self, valor, **_):
        if not re.search(r"[A-Za-zÁÉÍÓÚáéíóúÑñ]", valor) or not re.search(r"\d", valor):
            raise ValidationError("Incluye al menos una letra y un número.")

    @validates_schema
    def _coinciden(self, datos, **_):
        if datos.get("contrasena") != datos.get("confirmacion"):
            raise ValidationError("Las contraseñas no coinciden.", "confirmacion")


class AgregarElementoSchema(Schema):
    """POST /api/coleccion (RF-15)."""

    carta_id = fields.String(required=True)
    variante = fields.String(required=True)
    cantidad = fields.Integer(load_default=1, validate=validate.Range(min=1, max=999, error="La cantidad debe estar entre 1 y 999."))


class CambiarCantidadSchema(Schema):
    """PATCH /api/coleccion/<id> (RF-17)."""

    cantidad = fields.Integer(required=True, validate=validate.Range(min=1, max=999, error="La cantidad debe estar entre 1 y 999."))
