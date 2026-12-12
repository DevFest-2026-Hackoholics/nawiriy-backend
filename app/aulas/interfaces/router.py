import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.aulas.application.commands import CreateAulaCommand
from app.aulas.application.queries import GetAulasByDocenteQuery
from app.aulas.application.services import AulaCommandService, AulaQueryService
from app.aulas.infrastructure.repositories import SqlAlchemyAulaRepository
from app.aulas.interfaces.schemas import AulaIn, AulaOut, AulaResumen, AulasList
from app.shared.database import get_db

router = APIRouter(tags=["aulas"])


@router.post("/aulas", response_model=AulaOut, status_code=201)
def crear_aula(payload: AulaIn, db: Session = Depends(get_db)):
    service = AulaCommandService(SqlAlchemyAulaRepository(db))
    aula = service.crear_aula(CreateAulaCommand(docente=payload.docente, grados=payload.grados))
    return AulaOut(
        request_id=str(uuid.uuid4()),
        aula_id=aula.id,
        docente=aula.docente,
        grados=aula.grados,
        created_at=aula.creado_en,
    )


@router.get("/aulas/{docente}", response_model=AulasList)
def listar_aulas(docente: str, db: Session = Depends(get_db)):
    service = AulaQueryService(SqlAlchemyAulaRepository(db))
    aulas = service.listar_por_docente(GetAulasByDocenteQuery(docente=docente))
    return AulasList(
        request_id=str(uuid.uuid4()),
        aulas=[
            AulaResumen(aula_id=a.id, grados=a.grados, created_at=a.creado_en)
            for a in aulas
        ],
    )
