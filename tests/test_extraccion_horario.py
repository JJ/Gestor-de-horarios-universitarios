"""Pruebas de integración del extractor con el PDF real de horarios del GII.

Ejecutar junto a extraccion_horario.py:
    python test_extraccion_horario.py

Si el PDF está en otra ubicación, definir HORARIOS_PDF con su ruta.
"""

import csv
import os
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import pdfplumber

from src.extraccion.extraccion_horario import extraer, guardar_csv


BASE = Path(__file__).resolve().parent
NOMBRE_PDF = "Horarios_GII_(26-27).pdf"
Path(__file__).resolve().parent.parent / "Horarios_GII_(26-27).pdf"

PRIMERO_A = "1º A Grado en Ingeniería Informática"
PRIMERO_F = "1º F Grado en Ingeniería Informática"
SEGUNDO_A = "2º A Grado en Ingeniería Informática"
SEGUNDO_B = "2º B Grado en Ingeniería Informática"
CUARTO_IS = "4º Grado en Ingeniería Informática (Ingeniería del Software)"
CUARTO_CSI = "4º Grado en Ingeniería Informática (Computación y Sistemas Inteligentes)"
PRIMER_CUATRIMESTRE = "1er. cuatrimestre"
SEGUNDO_CUATRIMESTRE = "2º cuatrimestre"


class TestExtraccionHorario(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Extrae el PDF una sola vez y lee el CSV recién generado."""
        ruta = Path(__file__).resolve().parent.parent / "Horarios_GII_(26-27).pdf"
        if not ruta.is_file() and "HORARIOS_PDF" not in os.environ:
            ruta = BASE / "data" / NOMBRE_PDF
        if not ruta.is_file():
            raise FileNotFoundError(f"PDF no encontrado: {ruta}. Define HORARIOS_PDF.")

        with pdfplumber.open(ruta) as documento:
            registros = extraer(documento)
        with tempfile.TemporaryDirectory() as directorio:
            destino = Path(directorio) / "horarios_extraidos.csv"
            guardar_csv(registros, destino)
            with destino.open(encoding="utf-8-sig", newline="") as fichero:
                lector = csv.DictReader(fichero)
                cls.columnas = lector.fieldnames
                cls.registros = list(lector)

    def comprobar_celda(self, horario, cuatrimestre, hora, dia, esperados):
        """Compara todas las sesiones de la celda, incluyendo posibles duplicados."""
        # Ignora únicamente diferencias de espacios en los títulos del PDF.
        normalizar = lambda texto: " ".join(texto.split())
        self.assertIn("grupo", self.columnas)
        self.assertIn("subgrupo", self.columnas)
        self.assertTrue(any(
            normalizar(r["horario"]) == normalizar(horario)
            and normalizar(r["cuatrimestre"]) == normalizar(cuatrimestre)
            for r in self.registros
        ), f"No se encontró el horario {horario}, {cuatrimestre}")

        obtenidos = [
            (r["asignatura"], r["grupo"], r["subgrupo"], r["aula"])
            for r in self.registros
            if normalizar(r["horario"]) == normalizar(horario)
            and normalizar(r["cuatrimestre"]) == normalizar(cuatrimestre)
            and r["hora"] == hora and r["dia"] == dia
        ]
        self.assertEqual(Counter(obtenidos), Counter(esperados),
                         f"{horario}, {cuatrimestre}, {hora}, {dia}")

    def test_01_celda_vacia(self):
        self.comprobar_celda(PRIMERO_A, PRIMER_CUATRIMESTRE,
                            "8:30-9:30", "Lunes", [])

    def test_02_franja_con_un_extremo_incorrecto(self):
        self.comprobar_celda(PRIMERO_A, PRIMER_CUATRIMESTRE,
                            "7:30-8:30", "Lunes", [])

    def test_03_franja_con_ambos_extremos_incorrectos(self):
        self.comprobar_celda(PRIMERO_A, PRIMER_CUATRIMESTRE,
                            "6:30-7:30", "Lunes", [])

    def test_04_celda_unica_teoria(self):
        self.comprobar_celda(PRIMERO_A, PRIMER_CUATRIMESTRE,
                            "9:30-10:30", "Lunes", [("FFT", "A", "", "0.7")])

    def test_05_doble_normal(self):
        self.comprobar_celda(PRIMERO_F, PRIMER_CUATRIMESTRE,
                            "15:30-16:30", "Martes", [
                                ("FP", "F", "F1", "3.8"),
                                ("ALEM", "F", "F2", "1.2"),
                            ])

    def test_06_teoria_con_dos_aulas(self):
        self.comprobar_celda(CUARTO_CSI, SEGUNDO_CUATRIMESTRE,
                            "11:30-12:30", "Lunes", [("RI", "", "", "3.11/3.7")])


if __name__ == "__main__":
    unittest.main(verbosity=2)
