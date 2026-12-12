import uuid

from fastapi import APIRouter, Depends, UploadFile, Form
from sqlalchemy.orm import Session

from app.aulas.infrastructure.repositories import SqlAlchemyAulaLookup, SqlAlchemyEstudianteLookup
from app.lectura.application.commands import AnalyzeReadingCommand, GeneratePracticeTextCommand
from app.lectura.application.queries import GetTextsQuery, GetTextByIdQuery, GetHistorialQuery
from app.lectura.application.services import (
    ReadingAnalysisCommandService, PracticeTextCommandService,
    TextQueryService, HistorialQueryService,
)
from app.lectura.infrastructure.gemini_client import GeminiTextGenerationClient
from app.lectura.infrastructure.gemma_client import HttpGemmaTranscriptionClient
from app.lectura.infrastructure.repositories import SqlAlchemyTextoRepository, SqlAlchemyLecturaRepository
from app.lectura.interfaces.schemas import (
    TextsList, TextSummary, TextDetail, ReadingAnalyzeOut, PracticeTextIn, PracticeTextOut,
    HistorialOut, LecturaHistorialOut,
)
from app.shared.database import get_db
from app.shared.errors import text_required

router = APIRouter(tags=["lectura"])


@router.get("/texts", response_model=TextsList)
def listar_textos(db: Session = Depends(get_db)):
    service = TextQueryService(SqlAlchemyTextoRepository(db))
    textos = service.listar(GetTextsQuery())
    return TextsList(
        request_id=str(uuid.uuid4()),
        texts=[TextSummary(text_id=t.id, title=t.titulo, grade=t.grado, word_count=t.word_count) for t in textos],
    )


@router.get("/texts/{text_id}", response_model=TextDetail)
def obtener_texto(text_id: str, db: Session = Depends(get_db)):
    service = TextQueryService(SqlAlchemyTextoRepository(db))
    t = service.obtener(GetTextByIdQuery(text_id=text_id))
    return TextDetail(text_id=t.id, title=t.titulo, grade=t.grado, word_count=t.word_count, content=t.contenido)


@router.post("/readings/analyze", response_model=ReadingAnalyzeOut)
async def analizar_lectura(
    audio: UploadFile,
    text_id: str | None = Form(default=None),
    reference_text: str | None = Form(default=None),
    student_alias: str | None = Form(default=None),
    grade: int | None = Form(default=None),
    aula_id: str | None = Form(default=None),
    db: Session = Depends(get_db),
):
    if not text_id and not reference_text:
        raise text_required()

    audio_bytes = await audio.read()

    service = ReadingAnalysisCommandService(
        textos=SqlAlchemyTextoRepository(db),
        lecturas=SqlAlchemyLecturaRepository(db),
        transcription_client=HttpGemmaTranscriptionClient(),
        estudiante_lookup=SqlAlchemyEstudianteLookup(db),
    )
    resultado = service.analizar(AnalyzeReadingCommand(
        audio_bytes=audio_bytes,
        audio_filename=audio.filename or "audio.wav",
        text_id=text_id,
        reference_text=reference_text,
        student_alias=student_alias,
        grade=grade,
        aula_id=aula_id,
    ))

    lectura = resultado["lectura"]
    return ReadingAnalyzeOut(
        request_id=str(uuid.uuid4()),
        created_at=lectura.creado_en,
        text_id=lectura.texto_id,
        student_alias=lectura.student_alias,
        grade=lectura.grade,
        model_id=lectura.model_id,
        transcription=lectura.transcription,
        duration_seconds=lectura.duration_seconds,
        metrics=resultado["metrics"].__dict__,
        alignment=[a.__dict__ for a in resultado["alignment"]],
        difficult_words=resultado["difficult_words"],
        warnings=resultado["warnings"],
        saved_to_history=resultado["saved_to_history"],
    )


@router.post("/practice-texts", response_model=PracticeTextOut)
def generar_texto_practica(payload: PracticeTextIn):
    service = PracticeTextCommandService(GeminiTextGenerationClient())
    resultado = service.generar(GeneratePracticeTextCommand(
        words=payload.words, grade=payload.grade, length_words=payload.length_words,
    ))
    return PracticeTextOut(request_id=str(uuid.uuid4()), **resultado)


@router.get("/aulas/{aula_id}/estudiantes/{alias}/historial", response_model=HistorialOut)
def historial_estudiante(aula_id: str, alias: str, db: Session = Depends(get_db)):
    service = HistorialQueryService(SqlAlchemyLecturaRepository(db), SqlAlchemyAulaLookup(db))
    lecturas = service.obtener(GetHistorialQuery(aula_id=aula_id, alias=alias))
    return HistorialOut(
        request_id=str(uuid.uuid4()),
        aula_id=aula_id,
        student_alias=alias,
        lecturas=[
            LecturaHistorialOut(
                fecha=l.creado_en, text_id=l.texto_id, wcpm=l.wcpm,
                accuracy_pct=l.accuracy_pct, substitutions=l.substitutions, omissions=l.omissions,
            )
            for l in lecturas
        ],
    )
