import httpx

from app.lectura.application.ports import GemmaTranscriptionClient, TranscripcionResultado
from app.shared.config import settings
from app.shared.errors import model_busy, model_not_ready


class HttpGemmaTranscriptionClient(GemmaTranscriptionClient):
    """Llama al endpoint /transcribir del servicio de Gemma en Kaggle (vía ngrok)."""

    def transcribir(self, audio_bytes: bytes, texto_esperado: str) -> TranscripcionResultado:
        try:
            with httpx.Client(timeout=90) as client:
                resp = client.post(
                    f"{settings.gemma_service_url}/transcribir",
                    files={"audio": ("audio.wav", audio_bytes, "application/octet-stream")},
                    data={"texto_esperado": texto_esperado},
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
            transcripcion=data.get("transcripcion", ""),
            model_id=data.get("model_id", settings.gemma_model_id),
        )
