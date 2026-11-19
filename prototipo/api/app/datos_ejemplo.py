"""Datos de ejemplo mientras no existe la base de datos (los carga el ETL en producción)."""

CARTAS = [
    {"id": "base1-2", "nombre": "Blastoise", "expansion": "Base", "numero": "2/102", "rareza": "Rare Holo",
     "tipo": "Agua", "supertipo": "Pokémon", "lanzamiento": "1999-01-09",
     "variantes": [{"nombre": "Unlimited Holofoil", "precio": "129.50"}, {"nombre": "1st Edition Holofoil", "precio": "1450.00"}]},
    {"id": "base1-4", "nombre": "Charizard", "expansion": "Base", "numero": "4/102", "rareza": "Rare Holo",
     "tipo": "Fuego", "supertipo": "Pokémon", "lanzamiento": "1999-01-09",
     "variantes": [{"nombre": "Unlimited Holofoil", "precio": "412.00"}, {"nombre": "1st Edition Holofoil", "precio": "6850.00"}]},
    {"id": "base1-58", "nombre": "Pikachu", "expansion": "Base", "numero": "58/102", "rareza": "Común",
     "tipo": "Eléctrico", "supertipo": "Pokémon", "lanzamiento": "1999-01-09",
     "variantes": [{"nombre": "Unlimited Normal", "precio": "6.85"}]},
    {"id": "base1-63", "nombre": "Squirtle", "expansion": "Base", "numero": "63/102", "rareza": "Común",
     "tipo": "Agua", "supertipo": "Pokémon", "lanzamiento": "1999-01-09",
     "variantes": [{"nombre": "1st Edition Normal", "precio": "14.26"}, {"nombre": "Unlimited Normal", "precio": "3.90"}]},
    {"id": "base3-2", "nombre": "Articuno", "expansion": "Fossil", "numero": "2/62", "rareza": "Rare Holo",
     "tipo": "Agua", "supertipo": "Pokémon", "lanzamiento": "1999-10-10",
     "variantes": [{"nombre": "Unlimited Holofoil", "precio": "99.00"}]},
    {"id": "base3-5", "nombre": "Gengar", "expansion": "Fossil", "numero": "5/62", "rareza": "Rare Holo",
     "tipo": "Psíquico", "supertipo": "Pokémon", "lanzamiento": "1999-10-10",
     "variantes": [{"nombre": "Unlimited Holofoil", "precio": "58.75"}]},
    {"id": "neo1-56", "nombre": "Cyndaquil", "expansion": "Neo Genesis", "numero": "56/111", "rareza": "Común",
     "tipo": "Fuego", "supertipo": "Pokémon", "lanzamiento": "2000-12-16",
     "variantes": [{"nombre": "Unlimited Normal", "precio": None}]},
    {"id": "sv3pt5-151", "nombre": "Mew ex", "expansion": "151", "numero": "151/165", "rareza": "Double Rare",
     "tipo": "Psíquico", "supertipo": "Pokémon", "lanzamiento": "2023-09-22",
     "variantes": [{"nombre": "Holofoil", "precio": "185.00"}]},
]


def imagenes(carta_id: str) -> dict:
    conjunto, numero = carta_id.split("-", 1)
    base = f"https://images.pokemontcg.io/{conjunto}/{numero}"
    return {"small": f"{base}.png", "large": f"{base}_hires.png"}
