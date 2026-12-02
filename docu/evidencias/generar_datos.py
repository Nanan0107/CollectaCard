"""Genera los datos del Informe de evidencias (archivos datos_*.tex) a partir del repositorio, de la base de
datos del sistema levantado con Docker Compose y de los resultados de las pruebas.

    python3 docu/evidencias/generar_datos.py [--compose "docker compose"] [--pytest backend/.venv/bin/pytest]

Se ejecuta desde la raíz del repositorio con el sistema levantado (docker compose up --build).
"""
import argparse
import json
import re
import shlex
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
SALIDA = Path(__file__).resolve().parent
INICIO_ETAPA2 = "f273522"  # merge del PR #2: fin de las correcciones de la Etapa 1
REFERENCIA = "HEAD"  # versión que se entrega
NOMBRES = {"garrincha69": "Jafeth Pérez Mora", "dkev966": "Kevin Méndez Herrera",
           "nanan": "Fabián Agüero Monge", "nanan0107": "Fabián Agüero Monge"}


def tex(texto: str) -> str:
    reemplazos = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
                  "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}", "→": r"$\rightarrow$",
                  "«": "<<", "»": ">>", "\"": r"\textquotedbl{}"}
    return "".join(reemplazos.get(c, c) for c in (texto or ""))


def miles(n: int) -> str:
    return f"{n:,}".replace(",", r"\,")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True, check=True).stdout


def nombre(autor: str) -> str:
    return NOMBRES.get(autor.strip().lower(), autor)


def repositorio() -> str:
    filas = []
    for linea in git("log", "--merges", "--first-parent", REFERENCIA, "--format=%h|%s|%ad|%an", "--date=format:%d/%m/%Y").splitlines():
        h, asunto, fecha, quien = linea.split("|")
        m = re.search(r"#(\d+) from [^/]+/(.+)$", asunto)
        if not m:
            continue
        autores = {}
        for a in git("log", "--no-merges", "--format=%an", f"{h}^1..{h}^2").split():
            autores[nombre(a)] = autores.get(nombre(a), 0) + 1
        detalle = ", ".join(f"{n} ({c})" for n, c in sorted(autores.items(), key=lambda x: -x[1]))
        filas.append((int(m.group(1)), m.group(2), fecha, nombre(quien), detalle, h))
    filas.sort()
    salida = [r"\begin{longtable}{|L{0.05\textwidth}|L{0.14\textwidth}|L{0.11\textwidth}|L{0.15\textwidth}|L{0.29\textwidth}|L{0.08\textwidth}|}",
              r"\hline \rowcolor{cab}\textbf{PR} & \textbf{Rama} & \textbf{Fusión} & \textbf{Fusionó} & \textbf{Commits incluidos (autor y cantidad)} & \textbf{Merge} \\ \hline \endhead"]
    for n, rama, fecha, quien, detalle, h in filas:
        salida.append(f"\\#{n} & \\texttt{{{tex(rama)}}} & {fecha} & {tex(quien)} & {tex(detalle)} & \\texttt{{{h}}} \\\\ \\hline")
    salida.append(r"\end{longtable}")

    totales, etapa2 = {}, {}
    for a in git("log", "--no-merges", "--format=%an").splitlines():
        totales[nombre(a)] = totales.get(nombre(a), 0) + 1
    for a in git("log", "--no-merges", "--format=%an", f"{INICIO_ETAPA2}..{REFERENCIA}").splitlines():
        etapa2[nombre(a)] = etapa2.get(nombre(a), 0) + 1
    salida += [r"\begin{longtable}{|L{0.4\textwidth}|L{0.22\textwidth}|L{0.25\textwidth}|}",
               r"\hline \rowcolor{cab}\textbf{Integrante} & \textbf{Commits (total)} & \textbf{Commits desde la Etapa 2} \\ \hline \endhead"]
    for n in sorted(totales, key=lambda x: -totales[x]):
        salida.append(f"{tex(n)} & {totales[n]} & {etapa2.get(n, 0)} \\\\ \\hline")
    salida.append(r"\end{longtable}")
    (SALIDA / "datos_repositorio.tex").write_text("\n".join(salida) + "\n", encoding="utf-8")

    commits = [r"{\footnotesize", r"\begin{longtable}{|L{0.09\textwidth}|L{0.08\textwidth}|L{0.19\textwidth}|L{0.52\textwidth}|}",
               r"\hline \rowcolor{cab}\textbf{Commit} & \textbf{Fecha} & \textbf{Autor} & \textbf{Mensaje} \\ \hline \endhead"]
    for linea in git("log", "--no-merges", "--reverse", "--format=%h|%ad|%an|%s", "--date=format:%d/%m", f"{INICIO_ETAPA2}..{REFERENCIA}").splitlines():
        h, fecha, autor, asunto = linea.split("|", 3)
        commits.append(f"\\texttt{{{h}}} & {fecha} & {tex(nombre(autor))} & {tex(asunto)} \\\\ \\hline")
    commits += [r"\end{longtable}", "}"]
    (SALIDA / "datos_commits.tex").write_text("\n".join(commits) + "\n", encoding="utf-8")
    return f"{len(filas)} PR"


CONSULTA_BD = r'''
import json
from sqlalchemy import text
from app.config import url_bd
from app.db import crear_motor
m = crear_motor(url_bd())
with m.connect() as c:
    q = lambda s: [list(f) for f in c.execute(text(s))]
    r = {
      "conteos": q("select 'expansiones', count(*) from expansiones union all select 'cartas', count(*) from cartas union all select 'historico_precios', count(*) from historico_precios union all select 'usuarios', count(*) from usuarios union all select 'coleccion_items', count(*) from coleccion_items union all select 'sesiones', count(*) from sesiones union all select 'ejecuciones_etl', count(*) from ejecuciones_etl"),
      "reales": q("select count(*), count(distinct fecha_fuente), min(fecha_fuente)::text, max(fecha_fuente)::text from historico_precios h join ejecuciones_etl e using(id_ejecucion) where coalesce(e.mensaje_error,'') not like 'SINT%'"),
      "sinteticos": q("select count(*), min(fecha_fuente)::text, max(fecha_fuente)::text from historico_precios h join ejecuciones_etl e using(id_ejecucion) where e.mensaje_error like 'SINT%'"),
      "ejecuciones": q("select id_ejecucion, to_char(inicio at time zone 'UTC','DD/MM/YYYY HH24:MI'), estado, array_to_string(expansiones, ', '), procesadas, insertadas, omitidas, fallidas, coalesce(round(extract(epoch from fin-inicio))::int, 0), coalesce(mensaje_error,'') from ejecuciones_etl order by id_ejecucion"),
      "expansiones": q("select e.nombre, e.id_expansion, count(distinct c.id_carta), count(h.*) from expansiones e join cartas c using(id_expansion) left join historico_precios h using(id_carta) group by 1,2 order by min(e.fecha_lanzamiento)"),
      "muestra": q("select c.id_carta, c.nombre, c.rareza, h.variante::text, h.precio_mercado::text, h.fecha_fuente::text from cartas c join lateral (select * from historico_precios x where x.id_carta=c.id_carta order by fecha_fuente desc, precio_mercado desc limit 1) h on true order by h.precio_mercado desc limit 12"),
    }
print(json.dumps(r))
'''


def base_de_datos(compose: list[str]) -> str:
    salida = subprocess.run([*compose, "exec", "-T", "api", "python", "-"], input=CONSULTA_BD, cwd=RAIZ,
                            capture_output=True, text=True, check=True).stdout
    d = json.loads(salida.strip().splitlines()[-1])
    t = [r"\begin{longtable}{|L{0.35\textwidth}|L{0.2\textwidth}|}", r"\hline \rowcolor{cab}\textbf{Tabla} & \textbf{Filas} \\ \hline \endhead"]
    t += [f"\\texttt{{{tex(n)}}} & {miles(v)}" + r" \\ \hline" for n, v in d["conteos"]]
    t.append(r"\end{longtable}")
    (n_r, dias, desde, hasta), = d["reales"]
    (n_s, desde_s, hasta_s), = d["sinteticos"]
    t.append(f"Precios reales (capturados por el ETL): {miles(n_r)} registros en {dias} fechas de la fuente, del {desde} al {hasta}. "
             f"Historial sintético de demostración: {miles(n_s)} registros, del {desde_s} al {hasta_s}, ligados a una ejecución marcada SINTÉTICO.")
    t += [r"\begin{longtable}{|L{0.3\textwidth}|L{0.15\textwidth}|L{0.15\textwidth}|L{0.2\textwidth}|}",
          r"\hline \rowcolor{cab}\textbf{Expansión} & \textbf{Id} & \textbf{Cartas} & \textbf{Precios} \\ \hline \endhead"]
    t += [f"{tex(a)} & \\texttt{{{tex(b)}}} & {c} & {miles(e)}" + r" \\ \hline" for a, b, c, e in d["expansiones"]]
    t.append(r"\end{longtable}")
    (SALIDA / "datos_bd.tex").write_text("\n".join(t) + "\n", encoding="utf-8")

    e = [r"{\footnotesize", r"\begin{longtable}{|L{0.03\textwidth}|L{0.11\textwidth}|L{0.09\textwidth}|L{0.17\textwidth}|L{0.06\textwidth}|L{0.07\textwidth}|L{0.06\textwidth}|L{0.05\textwidth}|L{0.09\textwidth}|}",
         r"\hline \rowcolor{cab}\textbf{Id} & \textbf{Inicio (UTC)} & \textbf{Estado} & \textbf{Expansiones} & \textbf{Proc.} & \textbf{Insert.} & \textbf{Omit.} & \textbf{Fall.} & \textbf{Duración} \\ \hline \endhead"]
    for i, ini, est, exps, p, ins, om, fa, seg, msg in d["ejecuciones"]:
        marca = r" \textit{(sintética)}" if msg.startswith("SINT") else ""
        e.append(f"{i} & {ini} & {tex(est)}{marca} & {tex(exps)} & {miles(p)} & {miles(ins)} & {om} & {fa} & {seg // 60} min {seg % 60} s \\\\ \\hline")
    e += [r"\end{longtable}", "}"]
    (SALIDA / "datos_etl.tex").write_text("\n".join(e) + "\n", encoding="utf-8")

    mu = [r"{\small", r"\begin{longtable}{|L{0.12\textwidth}|L{0.2\textwidth}|L{0.17\textwidth}|L{0.13\textwidth}|L{0.09\textwidth}|L{0.11\textwidth}|}",
          r"\hline \rowcolor{cab}\textbf{Id} & \textbf{Carta} & \textbf{Rareza} & \textbf{Variante} & \textbf{US\$} & \textbf{Fecha} \\ \hline \endhead"]
    mu += [f"\\texttt{{{tex(a)}}} & {tex(b)} & {tex(c or '')} & \\texttt{{{tex(v)}}} & {p} & {f} \\\\ \\hline" for a, b, c, v, p, f in d["muestra"]]
    mu += [r"\end{longtable}", "}"]
    (SALIDA / "datos_muestra.tex").write_text("\n".join(mu) + "\n", encoding="utf-8")
    return f"{d['conteos']}"


def pruebas(pytest: str) -> str:
    r = subprocess.run([pytest, "-q", "-p", "no:cacheprovider"], cwd=RAIZ / "backend", capture_output=True, text=True)
    resumen = r.stdout.strip().splitlines()[-1]
    por_archivo = {}
    for linea in subprocess.run([pytest, "--collect-only", "-q", "-p", "no:cacheprovider"], cwd=RAIZ / "backend",
                                capture_output=True, text=True).stdout.splitlines():
        if "::" in linea:
            archivo = linea.split("::")[0].replace("tests/", "")
            por_archivo[archivo] = por_archivo.get(archivo, 0) + 1
    t = [r"\begin{longtable}{|L{0.35\textwidth}|L{0.12\textwidth}|}", r"\hline \rowcolor{cab}\textbf{Archivo} & \textbf{Pruebas} \\ \hline \endhead"]
    t += [f"\\texttt{{{tex(a)}}} & {n} \\\\ \\hline" for a, n in sorted(por_archivo.items())]
    t += [r"\end{longtable}", f"Resultado de la ejecución: \\texttt{{{tex(resumen)}}}."]
    (SALIDA / "datos_pruebas.tex").write_text("\n".join(t) + "\n", encoding="utf-8")
    return resumen


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--compose", default="docker compose", help="comando de Docker Compose del sistema levantado")
    p.add_argument("--pytest", default=str(RAIZ / "backend/.venv/bin/pytest"))
    a = p.parse_args()
    print("Repositorio:", repositorio())
    print("Base de datos:", base_de_datos(shlex.split(a.compose)))
    print("Pruebas:", pruebas(a.pytest))


if __name__ == "__main__":
    main()
