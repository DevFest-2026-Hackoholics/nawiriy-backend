from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TextSummary(BaseModel):
    text_id: str
    title: str
    grade: int
    word_count: int


class TextDetail(TextSummary):
    content: str


class TextsList(BaseModel):
    request_id: str
    texts: list[TextSummary]


class AlignedWordOut(BaseModel):
    position: int | None
    original: str | None
    expected: str | None
    read: str | None
    status: str


class ReadingMetricsOut(BaseModel):
    reference_word_count: int
    correct_words: int
    attempted_words: int
    not_reached_words: int
    wcpm: float
    accuracy_pct: float
    substitutions: int
    omissions: int
    insertions: int


class WarningOut(BaseModel):
    code: str
    message: str


class ReadingAnalyzeOut(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    request_id: str
    created_at: datetime
    text_id: str | None
    student_alias: str | None
    grade: int | None
    model_id: str
    transcription: str
    duration_seconds: float
    metrics: ReadingMetricsOut
    alignment: list[AlignedWordOut]
    difficult_words: list[str]
    warnings: list[WarningOut]
    saved_to_history: bool


class PracticeTextIn(BaseModel):
    words: list[str]
    grade: int = 3
    length_words: int = 70


class PracticeTextOut(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    request_id: str
    model_id: str
    text: str
    word_count: int
    words_used: list[str]
    words_missing: list[str]


class LecturaHistorialOut(BaseModel):
    fecha: datetime
    text_id: str | None
    wcpm: float
    accuracy_pct: float
    substitutions: int
    omissions: int


class HistorialOut(BaseModel):
    request_id: str
    aula_id: str
    student_alias: str
    lecturas: list[LecturaHistorialOut]
