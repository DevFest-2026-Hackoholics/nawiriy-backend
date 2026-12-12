from sqlalchemy.orm import Session

from app.aulas.application.ports import AulaLookupPort, EstudianteLookupPort
from app.aulas.domain.models import Aula, Estudiante
from app.shared.errors import aula_not_found


class SqlAlchemyAulaRepository:
    def __init__(self, db: Session):
        self.db = db

    def crear(self, docente: str, grados: list[int]) -> Aula:
        aula = Aula(docente=docente, grados=grados)
        self.db.add(aula)
        self.db.commit()
        self.db.refresh(aula)
        return aula

    def listar_por_docente(self, docente: str) -> list[Aula]:
        return (
            self.db.query(Aula)
            .filter(Aula.docente == docente)
            .order_by(Aula.creado_en.asc())
            .all()
        )

    def obtener(self, aula_id: str) -> Aula | None:
        return self.db.query(Aula).filter(Aula.id == aula_id).first()


class SqlAlchemyEstudianteRepository:
    def __init__(self, db: Session):
        self.db = db

    def buscar_por_alias(self, aula_id: str, alias: str) -> Estudiante | None:
        return (
            self.db.query(Estudiante)
            .filter(Estudiante.aula_id == aula_id, Estudiante.alias == alias)
            .first()
        )

    def crear(self, aula_id: str, alias: str, grado: int | None) -> Estudiante:
        estudiante = Estudiante(aula_id=aula_id, alias=alias, grado=grado)
        self.db.add(estudiante)
        self.db.commit()
        self.db.refresh(estudiante)
        return estudiante


class SqlAlchemyEstudianteLookup(EstudianteLookupPort):
    """Implementación del puerto que usa 'lectura' para resolver/crear estudiantes,
    reutilizando los mismos repositorios de este bounded context."""

    def __init__(self, db: Session):
        self.aulas = SqlAlchemyAulaRepository(db)
        self.estudiantes = SqlAlchemyEstudianteRepository(db)

    def resolver_o_crear(self, aula_id: str, alias: str, grado: int | None) -> str:
        aula = self.aulas.obtener(aula_id)
        if aula is None:
            raise aula_not_found(aula_id)

        existente = self.estudiantes.buscar_por_alias(aula_id, alias)
        if existente is not None:
            return existente.id

        nuevo = self.estudiantes.crear(aula_id, alias, grado)
        return nuevo.id


class SqlAlchemyAulaLookup(AulaLookupPort):
    """Implementación del puerto que usa 'lectura' para validar que un aula
    existe, reutilizando el mismo repositorio de este bounded context."""

    def __init__(self, db: Session):
        self.aulas = SqlAlchemyAulaRepository(db)

    def existe(self, aula_id: str) -> bool:
        return self.aulas.obtener(aula_id) is not None
