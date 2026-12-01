"""Contraste WCAG 2.2 de los pares de colores del sistema de diseño (prototipo/web/src/styles/tokens.css)."""


def luminancia(hexa: str) -> float:
    h = hexa.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def razon(a: str, b: str) -> float:
    l1, l2 = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


PARES = [
    ("Texto principal sobre fondo cálido", "#111111", "#fbf8f2", 4.5),
    ("Texto secundario sobre fondo cálido", "#4b5563", "#fbf8f2", 4.5),
    ("Texto secundario sobre blanco (tarjetas)", "#4b5563", "#ffffff", 4.5),
    ("Texto secundario sobre crema (banners)", "#4b5563", "#faeec3", 4.5),
    ("Etiquetas de ejes de la gráfica sobre blanco", "#4b5563", "#ffffff", 4.5),
    ("Texto blanco sobre azul principal (botón, encabezado)", "#ffffff", "#1e55bb", 4.5),
    ("Texto principal sobre amarillo (pestaña activa, total)", "#111111", "#ffcc01", 4.5),
    ("Enlace azul sobre fondo cálido", "#1e55bb", "#fbf8f2", 4.5),
    ("Error rojo sobre blanco", "#b42339", "#ffffff", 4.5),
    ("Error rojo sobre fondo cálido", "#b42339", "#fbf8f2", 4.5),
    ("Quitar (rojo) sobre blanco", "#c0264b", "#ffffff", 4.5),
    ("Tendencia al alza (verde) sobre blanco", "#1a7f37", "#ffffff", 4.5),
    ("Tendencia a la baja sobre blanco", "#b42318", "#ffffff", 4.5),
    ("Tendencia estable sobre blanco", "#3b4a5a", "#ffffff", 4.5),
    ("Texto sobre aviso de antigüedad", "#111111", "#fdf3c4", 4.5),
    ("Botón deshabilitado: texto sobre su fondo", "#4b5563", "#e5e7eb", 4.5),
    ("Botón «−» deshabilitado sobre blanco", "#6b7280", "#ffffff", 4.5),
    ("Línea de la gráfica sobre blanco [elemento gráfico]", "#1e55bb", "#ffffff", 3.0),
    ("Borde de campos sobre blanco [componente]", "#231f20", "#ffffff", 3.0),
] + [(f"Chip de tipo {n}", "#111111", c, 4.5) for n, c in [
    ("Agua", "#dcebf6"), ("Fuego", "#fce1d7"), ("Psíquico", "#ece3f7"), ("Eléctrico", "#fdf3c4"), ("Planta", "#dff3dc"),
    ("Lucha", "#f3e2cf"), ("Incoloro", "#eeeeee"), ("Oscuro", "#dcdcdc"), ("Metal", "#e3e7ec"), ("Dragón", "#e8e2c8")]]

if __name__ == "__main__":
    fallas = 0
    for nombre, texto, fondo, minimo in PARES:
        r = razon(texto, fondo)
        fallas += r < minimo
        print(f"{'OK ' if r >= minimo else 'FALLA'} {r:5.2f}:1 (mín. {minimo}:1)  {nombre}  [{texto} / {fondo}]")
    print(f"\n{len(PARES)} pares medidos, {fallas} por debajo del mínimo WCAG 2.2 AA")
