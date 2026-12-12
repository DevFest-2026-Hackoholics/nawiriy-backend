from dataclasses import dataclass


@dataclass
class GetTextsQuery:
    pass


@dataclass
class GetTextByIdQuery:
    text_id: str


@dataclass
class GetHistorialQuery:
    aula_id: str
    alias: str
