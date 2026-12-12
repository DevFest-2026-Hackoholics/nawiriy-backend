"""Alineación determinística entre el texto esperado y la transcripción.

Deliberadamente NO se le pide a Gemma que cuente errores: esto es matemática
pura (distancia de edición a nivel de palabra), para que el resultado sea
reproducible y no dependa de "alucinaciones" del modelo.
"""

import difflib
import re
import unicodedata
from dataclasses import dataclass, field


def normalizar(texto: str) -> str:
    """minúsculas, sin tildes, sin signos de puntuación."""
    texto = texto.lower().strip()
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    texto = re.sub(r"[^\w\s]", "", texto, flags=re.UNICODE)
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto


def tokenizar_original(texto: str) -> list[str]:
    """Tokeniza el texto ORIGINAL (con tildes y signos) en palabras, en el
    mismo orden que normalizar(texto).split() produce para el normalizado."""
    return texto.split()


@dataclass
class AlignedWord:
    position: int | None
    original: str | None
    expected: str | None
    read: str | None
    status: str  # correct | substitution | omission | insertion | not_reached


@dataclass
class ReadingMetrics:
    reference_word_count: int
    correct_words: int
    attempted_words: int
    not_reached_words: int
    wcpm: float
    accuracy_pct: float
    substitutions: int
    omissions: int
    insertions: int


@dataclass
class AlignmentResult:
    alignment: list[AlignedWord] = field(default_factory=list)
    metrics: ReadingMetrics = None
    difficult_words: list[str] = field(default_factory=list)


def alinear(texto_original: str, transcripcion: str, duration_seconds: float) -> AlignmentResult:
    originales = tokenizar_original(texto_original)
    esperadas = normalizar(texto_original).split()
    leidas = normalizar(transcripcion).split()

    assert len(originales) == len(esperadas), "tokenización original/normalizada debe calzar 1:1"

    matcher = difflib.SequenceMatcher(None, esperadas, leidas, autojunk=False)
    opcodes = matcher.get_opcodes()

    alignment: list[AlignedWord] = []
    last_read_index = -1  # índice (en 'leidas') de la última palabra efectivamente leída

    for tag, i1, i2, j1, j2 in opcodes:
        if tag == "equal":
            for offset in range(i2 - i1):
                i, j = i1 + offset, j1 + offset
                alignment.append(AlignedWord(i, originales[i], esperadas[i], leidas[j], "correct"))
                last_read_index = max(last_read_index, j)
        elif tag == "replace":
            n_exp = i2 - i1
            n_read = j2 - j1
            n_pares = min(n_exp, n_read)
            for offset in range(n_pares):
                i, j = i1 + offset, j1 + offset
                alignment.append(AlignedWord(i, originales[i], esperadas[i], leidas[j], "substitution"))
                last_read_index = max(last_read_index, j)
            # palabras esperadas sin pareja -> omisión (se reclasifican a not_reached después si quedan al final)
            for i in range(i1 + n_pares, i2):
                alignment.append(AlignedWord(i, originales[i], esperadas[i], None, "omission"))
            # palabras leídas de más sin pareja -> inserción
            for j in range(j1 + n_pares, j2):
                alignment.append(AlignedWord(None, None, None, leidas[j], "insertion"))
                last_read_index = max(last_read_index, j)
        elif tag == "delete":
            for i in range(i1, i2):
                alignment.append(AlignedWord(i, originales[i], esperadas[i], None, "omission"))
        elif tag == "insert":
            for j in range(j1, j2):
                alignment.append(AlignedWord(None, None, None, leidas[j], "insertion"))
                last_read_index = max(last_read_index, j)

    # Reclasificar a 'not_reached' el tramo final de omisiones que no tiene
    # ninguna palabra leída después (el estudiante simplemente no llegó ahí).
    if last_read_index < len(leidas) - 1 or last_read_index == -1:
        pass  # hay texto leído después de lo que llegamos a marcar como omisión; no aplica
    # Recorremos desde el final buscando el último elemento con position != None
    # que SÍ tuvo una palabra leída a continuación en el texto.
    ultimo_con_lectura_pos = None
    for aw in alignment:
        if aw.position is not None and aw.status in ("correct", "substitution"):
            ultimo_con_lectura_pos = aw.position

    if ultimo_con_lectura_pos is not None:
        for aw in alignment:
            if (
                aw.status == "omission"
                and aw.position is not None
                and aw.position > ultimo_con_lectura_pos
            ):
                aw.status = "not_reached"
    elif last_read_index == -1:
        # no se reconoció ninguna palabra correcta/sustituida: todo quedó not_reached
        for aw in alignment:
            if aw.status == "omission":
                aw.status = "not_reached"

    # --- métricas ---
    reference_word_count = len(esperadas)
    correct_words = sum(1 for a in alignment if a.status == "correct")
    substitutions = sum(1 for a in alignment if a.status == "substitution")
    omissions = sum(1 for a in alignment if a.status == "omission")
    insertions = sum(1 for a in alignment if a.status == "insertion")
    not_reached_words = sum(1 for a in alignment if a.status == "not_reached")
    attempted_words = reference_word_count - not_reached_words

    minutos = duration_seconds / 60 if duration_seconds > 0 else 1 / 60
    wcpm = round(correct_words / minutos, 1)
    accuracy_pct = round(100 * correct_words / attempted_words, 1) if attempted_words > 0 else 0.0

    metrics = ReadingMetrics(
        reference_word_count=reference_word_count,
        correct_words=correct_words,
        attempted_words=attempted_words,
        not_reached_words=not_reached_words,
        wcpm=wcpm,
        accuracy_pct=accuracy_pct,
        substitutions=substitutions,
        omissions=omissions,
        insertions=insertions,
    )

    difficult_words = []
    for aw in alignment:
        if aw.status in ("substitution", "omission") and aw.original:
            palabra = aw.original.rstrip(".,;:!?¡¿\"'")
            if palabra not in difficult_words:
                difficult_words.append(palabra)

    return AlignmentResult(alignment=alignment, metrics=metrics, difficult_words=difficult_words)
