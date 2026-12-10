from dataclasses import dataclass

from .franja_horaria import FranjaHoraria
from .grupo_asignatura import GrupoAsignatura


@dataclass(frozen=True)
class Clase:
    grupo: GrupoAsignatura
    franja: FranjaHoraria
    aula: str
