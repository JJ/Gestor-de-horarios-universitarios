from dataclasses import dataclass, field

from .clase import Clase
from .grupo_asignatura import GrupoAsignatura


@dataclass
class HorarioEstudiante:
    estudiante: str
    grupos: set[GrupoAsignatura] = field(compare=False)
    clases: set[Clase] = field(compare=False)
