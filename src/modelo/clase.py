from dataclasses import dataclass

from .franja_horaria import FranjaHoraria


@dataclass(frozen=True)
class Clase:
    asignatura: str
    grupo: str
    subgrupo: str | None
    franja: FranjaHoraria
    aula: str
