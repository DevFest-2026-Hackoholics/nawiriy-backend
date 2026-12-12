import google.generativeai as genai

from app.lectura.application.ports import TextGenerationClient, TextoGeneradoResultado
from app.shared.config import settings
from app.shared.errors import model_not_ready

MODEL_ID = "gemini-2.0-flash"


class GeminiTextGenerationClient(TextGenerationClient):
    """Genera textos de práctica con la API de Gemini (texto puro, no necesita
    GPU ni el servicio de Kaggle)."""

    def generar_practica(self, words: list[str], grade: int, length_words: int) -> TextoGeneradoResultado:
        if not settings.gemini_api_key:
            raise model_not_ready("Falta configurar GEMINI_API_KEY.")

        prompt = (
            f"Escribe un texto de lectura en español de aproximadamente {length_words} palabras, "
            f"apropiado para un estudiante de {grade}.º grado de primaria en el Perú, "
            f"que use de forma natural las siguientes palabras: {', '.join(words)}. "
            "Devuelve solo el texto, sin título ni comillas."
        )

        try:
            genai.configure(api_key=settings.gemini_api_key)
            modelo = genai.GenerativeModel(MODEL_ID)
            respuesta = modelo.generate_content(prompt)
            texto = (respuesta.text or "").strip()
        except Exception as exc:
            raise model_not_ready(f"No se pudo generar el texto con Gemini: {exc}") from exc

        return TextoGeneradoResultado(texto=texto, model_id=MODEL_ID)
