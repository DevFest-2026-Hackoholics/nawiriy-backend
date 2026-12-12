from app.aulas.application.commands import CreateAulaCommand
from app.aulas.application.queries import GetAulasByDocenteQuery
from app.aulas.domain.models import Aula
from app.aulas.infrastructure.repositories import SqlAlchemyAulaRepository
from app.shared.errors import invalid_request


class AulaCommandService:
    def __init__(self, repo: SqlAlchemyAulaRepository):
        self.repo = repo

    def crear_aula(self, cmd: CreateAulaCommand) -> Aula:
        if not cmd.docente or not cmd.docente.strip():
            raise invalid_request("El nombre del docente es obligatorio.")
        if not cmd.grados or any(g < 1 or g > 6 for g in cmd.grados):
            raise invalid_request("Los grados deben estar entre 1 y 6.")
        return self.repo.crear(cmd.docente.strip(), cmd.grados)


class AulaQueryService:
    def __init__(self, repo: SqlAlchemyAulaRepository):
        self.repo = repo

    def listar_por_docente(self, query: GetAulasByDocenteQuery) -> list[Aula]:
        return self.repo.listar_por_docente(query.docente)
