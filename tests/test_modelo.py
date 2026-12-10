from dataclasses import FrozenInstanceError, replace
from datetime import time

import pytest

from src.modelo.clase import Clase
from src.modelo.franja_horaria import Cuatrimestre, DiaSemana, FranjaHoraria
from src.modelo.grupo_asignatura import GrupoAsignatura
from src.modelo.horario_estudiante import HorarioEstudiante

FRANJA = FranjaHoraria(Cuatrimestre.PRIMERO, DiaSemana.LUNES, time(8, 30), time(10, 30))
TEORIA = Clase(GrupoAsignatura("FP", "A", None), FRANJA, "1.2")
PRACTICAS = GrupoAsignatura("FP", "A", "1")
HORARIO_ANA = HorarioEstudiante("Ana", {PRACTICAS}, {TEORIA})


@pytest.mark.parametrize(
    "objeto_valor, atributo, valor",
    [
        (FRANJA, "dia", DiaSemana.MARTES),
        (TEORIA, "aula", "0.1"),
        (PRACTICAS, "subgrupo", "2"),
    ],
)
def test_los_objetos_valor_no_se_pueden_modificar(objeto_valor, atributo, valor):
    with pytest.raises(FrozenInstanceError):
        setattr(objeto_valor, atributo, valor)


def test_el_mismo_dia_y_hora_en_otro_cuatrimestre_es_otra_franja():
    assert FRANJA != replace(FRANJA, cuatrimestre=Cuatrimestre.SEGUNDO)


def test_el_horario_es_el_mismo_aunque_cambien_sus_grupos_y_clases():
    assert HORARIO_ANA == HorarioEstudiante("Ana", set(), set())


def test_los_horarios_de_estudiantes_distintos_son_distintos():
    assert HORARIO_ANA != replace(HORARIO_ANA, estudiante="Luis")
