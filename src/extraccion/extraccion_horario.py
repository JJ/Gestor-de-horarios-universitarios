"""Extrae los horarios del GII a CSV mediante pdfplumber.

Uso: python extraer_horarios_limites_corregidos.py "Horarios GII (26-27).pdf"
Dependencia: pip install pdfplumber
"""

import argparse
import csv
import re
from pathlib import Path

import pdfplumber

DIAS = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes")
HORA = re.compile(r"^\d{1,2}:\d{2}-\d{1,2}:\d{2}$")
ASIGNATURA = re.compile(r"^([A-ZÁÉÍÓÚÑ]{2,6}\d?)(?:\(([A-Z]\d+)\))?$")
GRUPO_NUMERICO = re.compile(r"^(DBA|DGP|MDA)([1-4])$")
GRUPO = re.compile(r"^\(([A-Z]\d+)\)$")
AULA = re.compile(r"-?\d+(?:\.\d+)?(?:/-?\d+(?:\.\d+)?)?")


def centro(palabra):
    """Devuelve la coordenada horizontal central de una palabra."""
    return (palabra["x0"] + palabra["x1"]) / 2


def en_fila(palabra, y0, y1):
    """Comprueba si el centro vertical de una palabra está en la fila."""
    return y0 <= (palabra["top"] + palabra["bottom"]) / 2 <= y1


def limites_dias(tabla):
    """Obtiene los cinco límites reales del horario de las celdas del PDF."""
    for fila in tabla.rows[1:]:
        celdas = [celda for celda in fila.cells if celda is not None]
        if len(celdas) == len(DIAS) + 1:
            return [(celda[0], celda[2]) for celda in celdas[1:]]
    return []


def obtener_hora(palabras, celda):
    """Encuentra la hora correspondiente a una celda de la primera columna."""
    if celda is None:
        return None

    x0, y0, x1, y1 = celda
    return next((p["text"] for p in palabras
                 if HORA.fullmatch(p["text"])
                 and x0 <= centro(p) <= x1
                 and en_fila(p, y0, y1)), None)


def obtener_grupo(palabras, posicion):
    """Lee el grupo cuando aparece separado del nombre de la asignatura."""
    if posicion + 1 >= len(palabras):
        return "", centro(palabras[posicion])

    actual, siguiente = palabras[posicion], palabras[posicion + 1]
    grupo = GRUPO.fullmatch(siguiente["text"])
    if not grupo or abs(siguiente["top"] - actual["top"]) >= 2:
        return "", centro(actual)
    if siguiente["x0"] - actual["x1"] >= 5:
        return "", centro(actual)

    return grupo.group(1), (actual["x0"] + siguiente["x1"]) / 2


def crear_materia(palabras, posicion):
    """Identifica una asignatura, su grupo y su posición."""
    palabra = palabras[posicion]
    encontrada = ASIGNATURA.fullmatch(palabra["text"])
    if encontrada is None:
        return None

    nombre = encontrada.group(1)
    grupo = encontrada.group(2) or ""
    numerico = GRUPO_NUMERICO.fullmatch(nombre)
    if numerico:
        nombre, grupo = numerico.groups()

    x = centro(palabra)
    if not grupo:
        grupo, x = obtener_grupo(palabras, posicion)

    return {"asignatura": nombre, "grupo": grupo,
            "x": x, "y": palabra["top"]}


def siguiente_palabra(palabra, palabras):
    """Obtiene la palabra inmediatamente a la derecha, en la misma línea."""
    candidatas = [p for p in palabras
                  if abs(p["top"] - palabra["top"]) < 2
                  and 0 <= p["x0"] - palabra["x1"] < 3]
    return min(candidatas, key=lambda p: p["x0"], default=None)


def completar_aula(aula, palabras):
    """Conserva los calificadores de aula, como (aux) o (ed. auxiliar)."""
    siguiente = siguiente_palabra(aula, palabras)
    if siguiente is None:
        return aula["text"]
    if siguiente["text"] == "(aux)":
        return aula["text"] + " (aux)"
    if siguiente["text"] != "(ed.":
        return aula["text"]

    final = siguiente_palabra(siguiente, palabras)
    if final is None or final["text"] not in ("aux)", "auxiliar)"):
        return aula["text"]
    return aula["text"] + " (ed. " + final["text"]


def obtener_aula(materia, palabras_fila):
    """Busca el aula debajo de la asignatura, por cercanía horizontal."""
    debajo = [p for p in palabras_fila
              if materia["y"] + 2 < p["top"] < materia["y"] + 13
              and (AULA.fullmatch(p["text"]) or p["text"] == "lab.")]
    if not debajo:
        return ""

    cercana = min(debajo, key=lambda p: abs(centro(p) - materia["x"]))
    if abs(centro(cercana) - materia["x"]) >= 23:
        return ""
    if cercana["text"] != "lab.":
        return completar_aula(cercana, palabras_fila)

    numeros = [p for p in debajo
               if p["top"] == cercana["top"] and p["x0"] >= cercana["x1"]]
    if not numeros:
        return "lab."
    return "lab. " + completar_aula(min(numeros, key=lambda p: p["x0"]), palabras_fila)


def asignaturas_en_franja(palabras, palabras_fila):
    """Extrae las asignaturas de un día y una franja horaria."""
    materias = [crear_materia(palabras, i) for i in range(len(palabras))]
    materias = [materia for materia in materias if materia is not None]
    for materia in materias:
        materia["aula"] = obtener_aula(materia, palabras_fila)
    return materias


def extraer_grupo_principal(titulo):
    """Obtiene el grupo A, B, C... de la cabecera del horario."""
    encontrado = re.match(r"\s*\d+\s*(?:[ºª°]|\.\s*º)?\s*([A-Z])(?=\s|$)", titulo)
    return encontrado.group(1) if encontrado else ""


def procesar_dia(dia, limites, palabras_fila, datos):
    """Genera los registros de un día dentro de una franja."""
    izquierda, derecha = limites
    palabras = sorted((p for p in palabras_fila if izquierda <= centro(p) < derecha),
                      key=lambda p: (round(p["top"], 1), p["x0"]))
    materias = asignaturas_en_franja(palabras, palabras_fila)
    return [{"pagina": datos["pagina"], "horario": datos["horario"],
             "cuatrimestre": datos["cuatrimestre"], "hora": datos["hora"],
             "dia": dia, "asignatura": m["asignatura"],
             "grupo": datos["grupo"], "subgrupo": m["grupo"],
             "aula": m["aula"]} for m in materias]


def procesar_fila(fila, palabras, zonas, datos):
    """Extrae las asignaturas de una franja horaria completa."""
    celda = fila.cells[0]
    hora = obtener_hora(palabras, celda)
    if hora is None:
        return []

    _, y0, _, y1 = celda
    palabras_fila = [p for p in palabras if en_fila(p, y0, y1)]
    registros = []
    for dia, limites in zip(DIAS, zonas):
        registros.extend(procesar_dia(dia, limites, palabras_fila, {**datos, "hora": hora}))
    return registros


def procesar_tabla(tabla, pagina_num):
    """Extrae los horarios de una tabla detectada por pdfplumber."""
    palabras = tabla.page.crop(tabla.bbox).extract_words(x_tolerance=2, y_tolerance=1)
    zonas = limites_dias(tabla)
    if not zonas:
        return []

    titulo = tabla.extract()[0][0] or ""
    titulo, _, cuatrimestre = titulo.partition("\n")
    datos = {"pagina": pagina_num, "horario": titulo, "cuatrimestre": cuatrimestre,
             "grupo": extraer_grupo_principal(titulo)}
    registros = []
    for fila in tabla.rows:
        registros.extend(procesar_fila(fila, palabras, zonas, datos))
    return registros


def procesar_pagina(pagina, numero):
    """Extrae todos los horarios de una página."""
    registros = []
    for tabla in pagina.find_tables():
        registros.extend(procesar_tabla(tabla, numero))
    return registros


def extraer(documento):
    """Extrae los horarios de todas las páginas del PDF."""
    registros = []
    for numero, pagina in enumerate(documento.pages, start=1):
        registros.extend(procesar_pagina(pagina, numero))
    return registros


def guardar_csv(registros, destino):
    """Escribe los horarios extraídos en un archivo CSV."""
    if not registros:
        raise ValueError("No se detectaron asignaturas. Revisa el formato del PDF.")

    with destino.open("w", newline="", encoding="utf-8-sig") as fichero:
        escritor = csv.DictWriter(fichero, fieldnames=registros[0].keys())
        escritor.writeheader()
        escritor.writerows(registros)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path, help="PDF de horarios de la ETSIIT")
    parser.add_argument("--salida", type=Path, default=Path("horarios_extraidos.csv"))
    args = parser.parse_args()

    with pdfplumber.open(args.pdf) as documento:
        registros = extraer(documento)
    guardar_csv(registros, args.salida)
    print(f"Extraídas {len(registros)} clases en {args.salida}")


if __name__ == "__main__":
    main()
