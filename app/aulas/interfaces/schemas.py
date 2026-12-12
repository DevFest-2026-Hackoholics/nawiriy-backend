from datetime import datetime

from pydantic import BaseModel, Field


class AulaIn(BaseModel):
    docente: str
    grados: list[int] = Field(min_length=1)


class AulaOut(BaseModel):
    request_id: str
    aula_id: str
    docente: str
    grados: list[int]
    created_at: datetime


class AulaResumen(BaseModel):
    aula_id: str
    grados: list[int]
    created_at: datetime


class AulasList(BaseModel):
    request_id: str
    aulas: list[AulaResumen]
