"""Esquemas Marshmallow (RNF-15): validan la entrada con las mismas reglas que el frontend."""
import re

from marshmallow import EXCLUDE, Schema, ValidationError, fields, validate, validates, validates_schema

RANGOS = ("7", "30", "90", "todo")
ORDENES = ("nombre-asc", "nombre-desc", "precio-asc", "precio-desc", "lanzamiento-desc")
REGEX_NUMERO = re.compile(r"^\s*(\d{1,3})\s*/\s*(\d{1,3})\s*$")  # 4/102 (RF-02)
SUPERTIPOS = ("Pokémon", "Entrenador", "Energía")


class _Base(Schema):
    class Meta:
        unknown = EXCLUDE


class BusquedaSchema(_Base):
    """Parámetros de GET /api/cartas (RF-01, RF-02, RF-04)."""

    q = fields.String(load_default="", validate=validate.Length(max=60, error="La búsqueda admite como máximo 60 caracteres."))
    expansion = fields.String(load_default="", validate=validate.Length(max=80))
    rareza = fields.String(load_default="", validate=validate.Length(max=40))
    tipo = fields.String(load_default="", validate=validate.OneOf(("",) + SUPERTIPOS, error="Tipo de carta no válido."))
    orden = fields.String(load_default="nombre-asc", validate=validate.OneOf(ORDENES, error="Orden no válido."))
    pagina = fields.Integer(load_default=1, validate=validate.Range(min=1, max=10000, error="La página debe ser 1 o mayor."))

    @validates("q")
    def _sin_caracteres_peligrosos(self, valor, **_):
        if re.search(r"[<>{}]", valor):
            raise ValidationError("La búsqueda contiene caracteres no permitidos.")
        if "/" in valor and not REGEX_NUMERO.match(valor):
            raise ValidationError("Escribe el número como 4/102.")


class RangoSchema(_Base):
    """Parámetros de /precios y /tendencia (RF-03, RF-13, RF-14)."""

    variante = fields.String(load_default=None, validate=validate.Length(max=40))
    rango = fields.String(load_default="30", validate=validate.OneOf(RANGOS, error="El rango debe ser 7, 30, 90 o todo."))


def _contrasena_valida(valor: str) -> None:
    if not re.search(r"[A-Za-zÁÉÍÓÚáéíóúÑñ]", valor) or not re.search(r"\d", valor):
        raise ValidationError("Incluye al menos una letra y un número.")


class LoginSchema(_Base):
    correo = fields.Email(required=True, validate=validate.Length(max=254),
                          error_messages={"invalid": "Escribe un correo válido.", "required": "Escribe tu correo."})
    contrasena = fields.String(required=True, validate=validate.Length(min=8, max=64, error="La contraseña debe tener entre 8 y 64 caracteres."),
                               error_messages={"required": "Escribe tu contraseña."})


class RegistroSchema(_Base):
    nombre = fields.String(required=True, validate=validate.Length(min=2, max=40, error="El nombre debe tener entre 2 y 40 caracteres."))
    correo = fields.Email(required=True, validate=validate.Length(max=254), error_messages={"invalid": "Escribe un correo válido."})
    contrasena = fields.String(required=True, validate=[
        validate.Length(min=8, max=64, error="La contraseña debe tener entre 8 y 64 caracteres."), _contrasena_valida])
    confirmacion = fields.String(required=True)

    @validates("nombre")
    def _nombre_no_vacio(self, valor, **_):
        if len(valor.strip()) < 2:
            raise ValidationError("El nombre debe tener entre 2 y 40 caracteres.")

    @validates_schema
    def _coinciden(self, datos, **_):
        if datos.get("contrasena") != datos.get("confirmacion"):
            raise ValidationError("Las contraseñas no coinciden.", "confirmacion")


class AgregarElementoSchema(_Base):
    """POST /api/coleccion (RF-15)."""

    cartaId = fields.String(required=True, validate=validate.Length(min=1, max=40))
    variante = fields.String(required=True, validate=validate.Length(min=1, max=40))
    cantidad = fields.Integer(load_default=1, validate=validate.Range(min=1, max=999, error="La cantidad debe estar entre 1 y 999."))


class TurnoSchema(_Base):
    rol = fields.String(required=True, validate=validate.OneOf(("user", "model")))
    texto = fields.String(required=True, validate=validate.Length(min=1, max=2000))


class ChatSchema(_Base):
    """POST /api/agente/chat (RF-18): el historial lo guarda el navegador; se acota para cuidar la cuota de Gemini."""

    mensaje = fields.String(required=True, validate=validate.Length(min=1, max=500, error="El mensaje debe tener entre 1 y 500 caracteres."),
                            error_messages={"required": "Escribe un mensaje."})
    historial = fields.List(fields.Nested(TurnoSchema), load_default=list,
                            validate=validate.Length(max=10, error="El historial admite como máximo 10 turnos."))

    @validates("mensaje")
    def _mensaje_valido(self, valor, **_):
        if not valor.strip():
            raise ValidationError("Escribe un mensaje.")
        if re.search(r"[<>{}]", valor):
            raise ValidationError("El mensaje contiene caracteres no permitidos.")


class CambiarCantidadSchema(_Base):
    """PATCH /api/coleccion/<carta>/<variante> (RF-17)."""

    cantidad = fields.Integer(required=True, validate=validate.Range(min=1, max=999, error="La cantidad debe estar entre 1 y 999."))
