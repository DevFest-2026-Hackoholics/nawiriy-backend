import uuid
from datetime import datetime, timezone

from sqlalchemy import String, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.shared.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Aula(Base):
    __tablename__ = "aulas"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    docente: Mapped[str] = mapped_column(String(120), nullable=False)
    grados: Mapped[list] = mapped_column(JSON, nullable=False)  # ej. [1, 3, 5]
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    estudiantes: Mapped[list["Estudiante"]] = relationship(back_populates="aula")


class Estudiante(Base):
    __tablename__ = "estudiantes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    aula_id: Mapped[str] = mapped_column(String(36), ForeignKey("aulas.id"), nullable=False)
    alias: Mapped[str] = mapped_column(String(40), nullable=False)  # seudónimo, nunca nombre real
    grado: Mapped[int | None] = mapped_column(nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    aula: Mapped["Aula"] = relationship(back_populates="estudiantes")
