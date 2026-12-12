from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class TranscripcionResultado:
    transcripcion: str
    model_id: str


@dataclass
class TextoGeneradoResultado:
    texto: str
    model_id: str


class GemmaTranscriptionClient(ABC):
    """Puerto hacia el servicio de Gemma (hoy: notebook en Kaggle + túnel ngrok).
    Implementado por un adapter HTTP en infrastructure/gemma_client.py."""

    @abstractmethod
    def transcribir(self, audio_bytes: bytes, texto_esperado: str) -> TranscripcionResultado:
        raise NotImplementedError


class TextGenerationClient(ABC):
    """Puerto para generar textos de práctica. Se implementa con la API de
    Gemini (texto puro, no necesita GPU) y no con el servicio de Kaggle, que
    se reserva solo para transcripción de audio."""

    @abstractmethod
    def generar_practica(self, words: list[str], grade: int, length_words: int) -> TextoGeneradoResultado:
        raise NotImplementedError
