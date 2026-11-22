"""Fuente falsa de TCGdex para las pruebas del ETL y de la siembra de demostración."""
from etl.fuente import CartaFuente, ErrorFuente, ExpansionFuente, PrecioFuente, RecursoNoEncontrado


class FuenteFalsa:
    origen_precio = "tcgplayer"

    def __init__(self, expansiones: dict[str, list[str]], fecha="2026-11-19T22:00:00Z"):
        self.expansiones = expansiones
        self.fecha = fecha
        self.fallan_expansiones: set[str] = set()
        self.fallan_cartas: set[str] = set()
        self.no_existen: set[str] = set()
        self.fallan_una_vez: set[str] = set()  # 502 transitorio: falla la primera vez y luego responde
        self.sufijo = ""  # cambia el nombre de las cartas para simular un cambio en la fuente
        self.al_obtener = lambda id_carta: None  # gancho de las pruebas (por ejemplo, avanzar un reloj)

    def obtener_expansion(self, id_expansion):
        if id_expansion in self.fallan_expansiones:
            raise ErrorFuente("HTTP 502")
        return ExpansionFuente(id_expansion, f"Exp {id_expansion}", "Serie", 10, "2024-01-01",
                               list(self.expansiones[id_expansion]))

    def obtener_carta(self, id_carta):
        self.al_obtener(id_carta)
        if id_carta in self.fallan_una_vez:
            self.fallan_una_vez.discard(id_carta)
            raise ErrorFuente("HTTP 503")
        if id_carta in self.no_existen:
            raise RecursoNoEncontrado("404")
        if id_carta in self.fallan_cartas:
            raise ErrorFuente("HTTP 502")
        id_exp, numero = id_carta.split("-")
        return CartaFuente(id_carta, id_exp, numero, f"Carta {id_carta}{self.sufijo}", "Pokémon", ["Basic"], "Common",
                           None, None, self.fecha,
                           [PrecioFuente("normal", 1.25, 1, 2), PrecioFuente("reverseHolofoil", None)])
