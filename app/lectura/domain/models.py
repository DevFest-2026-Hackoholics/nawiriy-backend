import uuid
from datetime import datetime, timezone

from sqlalchemy import String, Text, DateTime, Float, Integer, JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Texto(Base):
    __tablename__ = "textos"

    id: Mapped[str] = mapped_column(String(10), primary_key=True)  # ej. "t1"
    titulo: Mapped[str] = mapped_column(String(200), nullable=False)
    grado: Mapped[int] = mapped_column(Integer, nullable=False)
    contenido: Mapped[str] = mapped_column(Text, nullable=False)
    word_count: Mapped[int] = mapped_column(Integer, nullable=False)


class Lectura(Base):
    __tablename__ = "lecturas"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)

    estudiante_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("estudiantes.id"), nullable=True)
    texto_id: Mapped[str | None] = mapped_column(String(10), ForeignKey("textos.id"), nullable=True)
    reference_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    student_alias: Mapped[str | None] = mapped_column(String(40), nullable=True)
    grade: Mapped[int | None] = mapped_column(Integer, nullable=True)

    model_id: Mapped[str] = mapped_column(String(80), nullable=False)
    transcription: Mapped[str] = mapped_column(Text, nullable=False)
    duration_seconds: Mapped[float] = mapped_column(Float, nullable=False)

    reference_word_count: Mapped[int] = mapped_column(Integer, nullable=False)
    correct_words: Mapped[int] = mapped_column(Integer, nullable=False)
    attempted_words: Mapped[int] = mapped_column(Integer, nullable=False)
    not_reached_words: Mapped[int] = mapped_column(Integer, nullable=False)
    wcpm: Mapped[float] = mapped_column(Float, nullable=False)
    accuracy_pct: Mapped[float] = mapped_column(Float, nullable=False)
    substitutions: Mapped[int] = mapped_column(Integer, nullable=False)
    omissions: Mapped[int] = mapped_column(Integer, nullable=False)
    insertions: Mapped[int] = mapped_column(Integer, nullable=False)

    alignment: Mapped[list] = mapped_column(JSON, nullable=False)
    difficult_words: Mapped[list] = mapped_column(JSON, nullable=False)
    warnings: Mapped[list] = mapped_column(JSON, nullable=False)

    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    # NOTA: el audio NUNCA se guarda aquí ni en ningún lado del sistema.
