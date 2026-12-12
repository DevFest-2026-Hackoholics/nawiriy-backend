import uuid

from fastapi import Request
from fastapi.responses import JSONResponse


class ApiError(Exception):
    """Error de dominio/aplicación que se traduce 1:1 al formato de error del contrato."""

    def __init__(self, http_status: int, code: str, message: str, details: dict | None = None):
        self.http_status = http_status
        self.code = code
        self.message = message
        self.details = details or {}


# Atajos para los errores ya definidos en el contrato de API
def invalid_request(message: str, details: dict | None = None) -> ApiError:
    return ApiError(400, "INVALID_REQUEST", message, details)


def text_required() -> ApiError:
    return ApiError(400, "TEXT_REQUIRED", "Elige un texto antes de analizar.")


def text_not_found(text_id: str) -> ApiError:
    return ApiError(404, "TEXT_NOT_FOUND", f"El texto '{text_id}' no existe.", {"text_id": text_id})


def aula_not_found(aula_id: str) -> ApiError:
    return ApiError(404, "AULA_NOT_FOUND", f"El aula '{aula_id}' no existe.", {"aula_id": aula_id})


def file_too_large(max_mb: int) -> ApiError:
    return ApiError(413, "FILE_TOO_LARGE", f"El audio pesa más de {max_mb} MB.", {"max_file_mb": max_mb})


def unsupported_audio_format(formato: str) -> ApiError:
    return ApiError(415, "UNSUPPORTED_AUDIO_FORMAT", f"Formato de audio no compatible: {formato}")


def audio_unreadable() -> ApiError:
    return ApiError(422, "AUDIO_UNREADABLE", "No se pudo decodificar el audio.")


def audio_too_short(duration: float, min_seconds: int) -> ApiError:
    return ApiError(
        422, "AUDIO_TOO_SHORT",
        f"El audio dura {duration:.1f} s; el mínimo es {min_seconds} s.",
        {"duration_seconds": duration, "min_audio_seconds": min_seconds},
    )


def audio_too_long(duration: float, max_seconds: int) -> ApiError:
    return ApiError(
        422, "AUDIO_TOO_LONG",
        f"El audio dura {duration:.1f} s; el máximo es {max_seconds} s.",
        {"duration_seconds": duration, "max_audio_seconds": max_seconds},
    )


def empty_transcription() -> ApiError:
    return ApiError(422, "EMPTY_TRANSCRIPTION", "No se escuchó lectura en el audio.")


def model_busy() -> ApiError:
    return ApiError(429, "MODEL_BUSY", "El sistema está ocupado procesando otra petición.")


def model_not_ready(detalle: str = "El servicio de transcripción no respondió.") -> ApiError:
    return ApiError(503, "MODEL_NOT_READY", detalle)


def internal_error(detalle: str = "Ocurrió un error no previsto.") -> ApiError:
    return ApiError(500, "INTERNAL_ERROR", detalle)


async def api_error_handler(request: Request, exc: ApiError) -> JSONResponse:
    request_id = str(uuid.uuid4())
    return JSONResponse(
        status_code=exc.http_status,
        headers={"X-Request-Id": request_id},
        content={
            "request_id": request_id,
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
            },
        },
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    request_id = str(uuid.uuid4())
    return JSONResponse(
        status_code=500,
        headers={"X-Request-Id": request_id},
        content={
            "request_id": request_id,
            "error": {
                "code": "INTERNAL_ERROR",
                "message": str(exc),
                "details": {},
            },
        },
    )
