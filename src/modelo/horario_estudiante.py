from dataclasses import dataclass, field

from .clase import Clase
from .matricula import Matricula


@dataclass
class HorarioEstudiante:
    estudiante: str
    matriculas: set[Matricula] = field(compare=False)
    clases: set[Clase] = field(compare=False)
