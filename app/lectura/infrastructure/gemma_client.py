import asyncio

import httpx

from app.lectura.application.ports import GemmaTranscriptionClient, TranscripcionResultado
from app.shared.config import settings
from app.shared.errors import model_busy, model_not_ready

# Kaggle solo tiene un GPU: el backend central nunca debe mandarle dos
# transcripciones a la vez. El objeto vive aca, junto al recurso que protege,
# pero el acquire/release debe correr en la coroutine async del router
# (nunca dentro de este cliente ni de los servicios, que corren en un hilo
# del threadpool sin event loop propio).
gemma_lock = asyncio.Lock()


class HttpGemmaTranscriptionClient(GemmaTranscriptionClient):
    """Llama al endpoint /transcribe del servicio de Gemma en Kaggle (vía ngrok)."""

    def transcribir(self, audio_bytes: bytes, texto_esperado: str) -> TranscripcionResultado:
        try:
            with httpx.Client(timeout=90) as client:
                resp = client.post(
                    f"{settings.gemma_service_url}/transcribe",
                    files={"file": ("audio.wav", audio_bytes, "application/octet-stream")},
                    data={"reference_text": texto_esperado},
                    headers={"ngrok-skip-browser-warning": "true"},
                )
        except httpx.RequestError as exc:
            raise model_not_ready(f"No se pudo contactar al servicio de Gemma: {exc}") from exc

        if resp.status_code == 429:
            raise model_busy()
        if resp.status_code >= 500 or resp.status_code == 503:
            raise model_not_ready(f"El servicio de Gemma respondió {resp.status_code}.")
        resp.raise_for_status()

        data = resp.json()
        return TranscripcionResultado(
            transcripcion=data.get("transcript", ""),
            model_id=data.get("model", settings.gemma_model_id),
        )
