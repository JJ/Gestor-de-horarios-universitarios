from dataclasses import dataclass


@dataclass(frozen=True)
class Matricula:
    asignatura: str
    grupo: str
    subgrupo: str
