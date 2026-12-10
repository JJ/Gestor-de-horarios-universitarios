from dataclasses import dataclass


@dataclass(frozen=True)
class GrupoAsignatura:
    asignatura: str
    grupo: str
    subgrupo: str | None
