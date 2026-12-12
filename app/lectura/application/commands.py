from dataclasses import dataclass


@dataclass
class AnalyzeReadingCommand:
    audio_bytes: bytes
    audio_filename: str
    text_id: str | None
    reference_text: str | None
    student_alias: str | None
    grade: int | None
    aula_id: str | None


@dataclass
class GeneratePracticeTextCommand:
    words: list[str]
    grade: int
    length_words: int
