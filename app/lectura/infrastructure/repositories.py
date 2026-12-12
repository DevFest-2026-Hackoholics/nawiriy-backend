from sqlalchemy.orm import Session

from app.lectura.domain.models import Texto, Lectura


class SqlAlchemyTextoRepository:
    def __init__(self, db: Session):
        self.db = db

    def listar(self) -> list[Texto]:
        return self.db.query(Texto).order_by(Texto.grado.asc(), Texto.id.asc()).all()

    def obtener(self, text_id: str) -> Texto | None:
        return self.db.query(Texto).filter(Texto.id == text_id).first()


class SqlAlchemyLecturaRepository:
    def __init__(self, db: Session):
        self.db = db

    def guardar(self, **kwargs) -> Lectura:
        lectura = Lectura(**kwargs)
        self.db.add(lectura)
        self.db.commit()
        self.db.refresh(lectura)
        return lectura

    def historial_por_alias(self, aula_id: str, alias: str) -> list[Lectura]:
        # Se filtra por estudiante.aula_id a través de un join liviano con la
        # tabla de estudiantes (sin importar el modelo de 'aulas' directamente
        # aquí para no acoplar los bounded contexts).
        from app.aulas.domain.models import Estudiante  # import local, solo para el join

        return (
            self.db.query(Lectura)
            .join(Estudiante, Lectura.estudiante_id == Estudiante.id)
            .filter(Estudiante.aula_id == aula_id, Estudiante.alias == alias)
            .order_by(Lectura.creado_en.asc())
            .all()
        )
