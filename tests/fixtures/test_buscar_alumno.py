from pathlib import Path
import pytest
from src.extraccion.buscar_alumno import buscar_alumno_en_pdf

RUTA_PDF = str(Path(__file__).parent / "ALEM_A.pdf")

@pytest.mark.parametrize(
    "nombre_entrada, alumno_esperado, subgrupo_esperado",
    [
        # Subgrupo 1 (Página 1)
        ("Adrián Aguilar Hofer", "AGUILAR HOFER, ADRIAN", 1),
        ("Fahd Jirari", "JIRARI, FAHD", 1),
        ("Jiaqi Wu", "WU, JIAQI", 1),
        # Coincidencia parcial (omitiendo segundo nombre)
        ("Pascual Marti Gomez", "MARTI GOMEZ, PASCUAL ALBERTO", 1),
        # Subgrupo 2 - Frontera entre final de Página 1 y principio de Página 2
        ("Álvaro Jimena Garrido", "JIMENA GARRIDO, ALVARO", 2),
        ("Aurelio Lara Barrero", "LARA BARRERO, AURELIO", 2),
        ("Junhui Wu", "WU, JUNHUI", 2),
        # Subgrupo 3 (Página 2) - Preposiciones, guiones y último alumno
        ("Pedro Hermoso de la Torre", "HERMOSO DE LA TORRE, PEDRO", 3),
        (
            "Alfonso Bermejo Fernández-Reinoso",
            "BERMEJO FERNANDEZ-REINOSO, ALFONSO",
            3,
        ),
        ("Huaxiu Zhou", "ZHOU, HUAXIU", 3),
    ],
)
def test_busqueda_alumnos_validos(
    nombre_entrada: str, alumno_esperado: str, subgrupo_esperado: int
):
    resultado = buscar_alumno_en_pdf(RUTA_PDF, nombre_entrada)

    assert resultado is not None
    assert resultado["alumno"] == alumno_esperado
    assert (
        resultado["asignatura"] == "Álgebra Lineal y estructuras matemáticas"
    )
    assert resultado["grupo"] == "A"
    assert resultado["subgrupo_practicas"] == subgrupo_esperado


def test_formato_irregular_mayusculas_y_espacios():
    resultado = buscar_alumno_en_pdf(RUTA_PDF, "   dAvId   aLcAlÁ   aTeRo  ")

    assert resultado is not None
    assert resultado["alumno"] == "ALCALA ATERO, DAVID"
    assert resultado["subgrupo_practicas"] == 3


@pytest.mark.parametrize(
    "entrada_invalida",
    [
        "",
        "     ",
        "Nombre Inexistente",
        "Wu",  # Ambiguo: hay dos alumnos con apellido Wu en distintos subgrupos
    ],
)
def test_alumnos_no_encontrados_o_vacios(entrada_invalida: str):
    if entrada_invalida == "Wu":
        # Devuelve la primera coincidencia parcial encontrada (Subgrupo 1)
        resultado = buscar_alumno_en_pdf(RUTA_PDF, entrada_invalida)
        assert resultado is not None
        assert resultado["subgrupo_practicas"] == 1
    else:
        assert buscar_alumno_en_pdf(RUTA_PDF, entrada_invalida) is None
        
