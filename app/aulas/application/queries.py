from dataclasses import dataclass


@dataclass
class GetAulasByDocenteQuery:
    docente: str
