from dataclasses import dataclass


@dataclass
class CreateAulaCommand:
    docente: str
    grados: list[int]
