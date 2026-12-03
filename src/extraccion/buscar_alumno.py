import re
import unicodedata
import pdfplumber


def normalizar_tokens(texto: str) -> set[str]:
    """Convierte un nombre en un conjunto de palabras en mayúsculas sin tildes (conservando la Ñ).

    Permite buscar indistintamente como 'Nombre Apellidos' o 'Apellidos,
    Nombre'.
    """
    descompuesto = unicodedata.normalize("NFD", texto)
    sin_tildes = "".join(
        c
        for c in descompuesto
        if unicodedata.category(c) != "Mn" or c == "\u0303"
    )
    normalizado = unicodedata.normalize("NFC", sin_tildes).upper()
    return set(re.findall(r"[A-ZÑ0-9]+", normalizado))


def buscar_alumno_en_pdf(ruta_pdf: str, nombre_completo: str) -> dict | None:
    tokens_busqueda = normalizar_tokens(nombre_completo)
    if not tokens_busqueda:
        return None

    asignatura = None
    grupo = None
    coincidencia_parcial = None

    with pdfplumber.open(ruta_pdf) as pdf:
        # Extraer asignatura (primera línea) y grupo de la primera página
        texto_p1 = pdf.pages[0].extract_text() or ""
        lineas = [l.strip() for l in texto_p1.splitlines() if l.strip()]
        if lineas:
            asignatura = lineas[0]

        match_grupo = re.search(r"Grupo:\s*([A-Za-z0-9]+)", texto_p1)
        if match_grupo:
            grupo = match_grupo.group(1).strip()

        # Recorrer las tablas de todas las páginas
        for page in pdf.pages:
            if not grupo:
                texto_pag = page.extract_text() or ""
                m = re.search(r"Grupo:\s*([A-Za-z0-9]+)", texto_pag)
                if m:
                    grupo = m.group(1).strip()

            for tabla in page.extract_tables():
                for fila in tabla:
                    if not fila or len(fila) < 2:
                        continue

                    celda_nombre = (fila[0] or "").strip()
                    celda_subgrupo = (fila[1] or "").strip()

                    # Saltar filas de cabecera
                    if (
                        "apellidos" in celda_nombre.lower()
                        or not celda_subgrupo.isdigit()
                    ):
                        continue

                    tokens_fila = normalizar_tokens(celda_nombre)
                    datos_alumno = {
                        "alumno": celda_nombre,
                        "asignatura": asignatura,
                        "grupo": grupo,
                        "subgrupo_practicas": int(celda_subgrupo),
                    }

                    # Coincidencia exacta de palabras
                    if tokens_busqueda == tokens_fila:
                        return datos_alumno

                    # Coincidencia parcial (por si se omite un segundo nombre o apellido)
                    if (
                        tokens_busqueda.issubset(tokens_fila)
                        and coincidencia_parcial is None
                    ):
                        coincidencia_parcial = datos_alumno

    return coincidencia_parcial


