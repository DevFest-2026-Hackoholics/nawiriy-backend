import io

from app.aulas.application.ports import AulaLookupPort, EstudianteLookupPort
from app.lectura.application.commands import AnalyzeReadingCommand, GeneratePracticeTextCommand
from app.lectura.application.ports import GemmaTranscriptionClient, TextGenerationClient
from app.lectura.application.queries import GetTextsQuery, GetTextByIdQuery, GetHistorialQuery
from app.lectura.domain.alignment import alinear, normalizar
from app.lectura.domain.models import Texto, Lectura
from app.lectura.infrastructure.repositories import SqlAlchemyTextoRepository, SqlAlchemyLecturaRepository
from app.shared.config import settings
from app.shared.errors import (
    invalid_request, text_required, text_not_found, aula_not_found,
    unsupported_audio_format, audio_unreadable,
    audio_too_short, audio_too_long, empty_transcription,
)

ACCEPTED_FORMATS = {"wav", "webm", "ogg", "mp3", "m4a", "mp4"}


def _extension(filename: str) -> str:
    return (filename.rsplit(".", 1)[-1] if "." in filename else "").lower()


def _duracion_segundos(audio_bytes: bytes, extension: str) -> float:
    """Best-effort: decodifica el audio con pydub (requiere ffmpeg instalado)
    para medir su duración real. Si no se puede decodificar, se trata como
    audio ilegible en vez de adivinar la duración."""
    try:
        from pydub import AudioSegment
        fmt = extension if extension != "m4a" else "mp4"
        segment = AudioSegment.from_file(io.BytesIO(audio_bytes), format=fmt)
        return len(segment) / 1000.0
    except Exception as exc:
        raise audio_unreadable() from exc


class ReadingAnalysisCommandService:
    def __init__(
        self,
        textos: SqlAlchemyTextoRepository,
        lecturas: SqlAlchemyLecturaRepository,
        transcription_client: GemmaTranscriptionClient,
        estudiante_lookup: EstudianteLookupPort,
    ):
        self.textos = textos
        self.lecturas = lecturas
        self.transcription_client = transcription_client
        self.estudiante_lookup = estudiante_lookup

    def analizar(self, cmd: AnalyzeReadingCommand) -> dict:
        # 1. Resolver el texto esperado
        texto_obj: Texto | None = None
        if cmd.text_id:
            texto_obj = self.textos.obtener(cmd.text_id)
            if texto_obj is None:
                raise text_not_found(cmd.text_id)
            texto_esperado = texto_obj.contenido
            grado = cmd.grade if cmd.grade is not None else texto_obj.grado
        elif cmd.reference_text:
            if not (10 <= len(cmd.reference_text) <= 1000):
                raise invalid_request("reference_text debe tener entre 10 y 1000 caracteres.")
            texto_esperado = cmd.reference_text
            grado = cmd.grade
        else:
            raise text_required()

        # 2. Validar el audio
        extension = _extension(cmd.audio_filename)
        if extension not in ACCEPTED_FORMATS:
            raise unsupported_audio_format(extension or "desconocido")

        size_mb = len(cmd.audio_bytes) / (1024 * 1024)
        if size_mb > settings.max_file_mb:
            from app.shared.errors import file_too_large
            raise file_too_large(settings.max_file_mb)

        duration = _duracion_segundos(cmd.audio_bytes, extension)
        if duration < settings.min_audio_seconds:
            raise audio_too_short(duration, settings.min_audio_seconds)
        if duration > settings.max_audio_seconds:
            raise audio_too_long(duration, settings.max_audio_seconds)

        # 3. Transcribir (Gemma, servicio externo en Kaggle)
        resultado = self.transcription_client.transcribir(cmd.audio_bytes, texto_esperado)
        if not resultado.transcripcion.strip():
            raise empty_transcription()

        # 4. Alineación determinística (nunca se le pide a Gemma que "califique")
        alineacion = alinear(texto_esperado, resultado.transcripcion, duration)

        # 5. Avisos no bloqueantes
        warnings = []
        m = alineacion.metrics
        if m.accuracy_pct < 30 and m.attempted_words >= 10:
            warnings.append({"code": "POSSIBLE_WRONG_TEXT", "message": "¿El estudiante leyó el texto seleccionado?"})
        if m.reference_word_count > 0 and m.insertions > 0.2 * m.reference_word_count:
            warnings.append({"code": "MANY_INSERTIONS", "message": "Hay mucho ruido o palabras extra; intenta grabar en un lugar más silencioso."})
        if m.not_reached_words > 0:
            warnings.append({"code": "TEXT_NOT_FINISHED", "message": "La lectura no llegó al final del texto (no se penaliza)."})

        # 6. Persistir en el historial, solo si llegan aula_id + alias
        saved_to_history = False
        estudiante_id = None
        if cmd.aula_id and cmd.student_alias:
            estudiante_id = self.estudiante_lookup.resolver_o_crear(cmd.aula_id, cmd.student_alias, grado)
            saved_to_history = True

        lectura = self.lecturas.guardar(
            estudiante_id=estudiante_id,
            texto_id=texto_obj.id if texto_obj else None,
            reference_text=None if texto_obj else texto_esperado,
            student_alias=cmd.student_alias,
            grade=grado,
            model_id=resultado.model_id,
            transcription=resultado.transcripcion,
            duration_seconds=duration,
            reference_word_count=m.reference_word_count,
            correct_words=m.correct_words,
            attempted_words=m.attempted_words,
            not_reached_words=m.not_reached_words,
            wcpm=m.wcpm,
            accuracy_pct=m.accuracy_pct,
            substitutions=m.substitutions,
            omissions=m.omissions,
            insertions=m.insertions,
            alignment=[vars(a) for a in alineacion.alignment],
            difficult_words=alineacion.difficult_words,
            warnings=warnings,
        )

        return {
            "lectura": lectura,
            "alignment": alineacion.alignment,
            "metrics": m,
            "difficult_words": alineacion.difficult_words,
            "warnings": warnings,
            "saved_to_history": saved_to_history,
        }


class PracticeTextCommandService:
    def __init__(self, generation_client: TextGenerationClient):
        self.generation_client = generation_client

    def generar(self, cmd: GeneratePracticeTextCommand) -> dict:
        if not (1 <= len(cmd.words) <= 10):
            raise invalid_request("Debes enviar entre 1 y 10 palabras.")
        if any(len(w) > 30 for w in cmd.words):
            raise invalid_request("Cada palabra debe tener hasta 30 caracteres.")
        if not (40 <= cmd.length_words <= 120):
            raise invalid_request("length_words debe estar entre 40 y 120.")

        resultado = self.generation_client.generar_practica(cmd.words, cmd.grade, cmd.length_words)

        texto_normalizado = normalizar(resultado.texto)
        words_used = [w for w in cmd.words if normalizar(w) in texto_normalizado]
        words_missing = [w for w in cmd.words if w not in words_used]
        word_count = len(texto_normalizado.split())

        return {
            "model_id": resultado.model_id,
            "text": resultado.texto,
            "word_count": word_count,
            "words_used": words_used,
            "words_missing": words_missing,
        }


class TextQueryService:
    def __init__(self, textos: SqlAlchemyTextoRepository):
        self.textos = textos

    def listar(self, _: GetTextsQuery) -> list[Texto]:
        return self.textos.listar()

    def obtener(self, query: GetTextByIdQuery) -> Texto:
        texto = self.textos.obtener(query.text_id)
        if texto is None:
            raise text_not_found(query.text_id)
        return texto


class HistorialQueryService:
    def __init__(self, lecturas: SqlAlchemyLecturaRepository, aulas: AulaLookupPort):
        self.lecturas = lecturas
        self.aulas = aulas

    def obtener(self, query: GetHistorialQuery) -> list[Lectura]:
        if not self.aulas.existe(query.aula_id):
            raise aula_not_found(query.aula_id)
        return self.lecturas.historial_por_alias(query.aula_id, query.alias)
