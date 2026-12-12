# Lee Conmigo / Nawiry — Backend Central

Monolito en FastAPI, organizado en dos bounded contexts (`app/aulas`, `app/lectura`),
cada uno con sus capas `domain / application / infrastructure / interfaces`.
Un solo proceso, una sola base de datos — nada de microservicios.

## Levantar en local

```bash
pip install -r requirements.txt --break-system-packages
cp .env.example .env
# edita .env: como mínimo GEMMA_SERVICE_URL (la URL de ngrok del notebook de Kaggle)

# Opción rápida (SQLite, no necesita Postgres):
#   deja DATABASE_URL=sqlite:///./lee_conmigo.db en el .env

# Opción con Postgres:
#   docker compose up -d
#   DATABASE_URL=postgresql+psycopg://leeconmigo:leeconmigo@localhost:5432/leeconmigo

python -m scripts.seed_textos     # siembra el catálogo de textos (una vez)
uvicorn app.main:app --reload --port 8000
```

Luego abre `http://localhost:8000/docs` para probar los endpoints desde Swagger.

## Lo que falta que completes tú (no lo inventé, son datos propios del equipo)

1. **`.env` → `GEMMA_SERVICE_URL`**: la URL de ngrok que les da el notebook de Kaggle
   cada vez que lo levantan. Cambia en cada reinicio de la sesión de Kaggle —
   actualícenla aquí cada vez.
2. **El notebook de Kaggle en sí** (`scripts/gemma_service_kaggle.py` es el
   esqueleto): hay que completar la carga real del modelo Gemma y la llamada al
   processor con el formato exacto que pida la tarjeta del modelo en Hugging Face.
   Dejé marcados los `# TODO` donde va eso.
3. **`scripts/seed_textos.py`**: los 4 textos que puse son de relleno — reemplácenlos
   por los que escriban ustedes o tomen de una fuente con licencia abierta (ej. MINEDU).
4. **ffmpeg**: `pydub` (usado para medir la duración del audio) lo necesita instalado
   en la máquina donde corra este backend. En Ubuntu/Debian: `sudo apt install ffmpeg`.
   En Mac: `brew install ffmpeg`.

## Endpoints implementados

Coinciden 1:1 con `lee-conmigo-api-contract.md` (v1.1.0):
`GET /api/v1/health`, `GET /api/v1/texts`, `GET /api/v1/texts/{text_id}`,
`POST /api/v1/readings/analyze`, `POST /api/v1/practice-texts`,
`POST /api/v1/aulas`, `GET /api/v1/aulas/{docente}`,
`GET /api/v1/aulas/{aula_id}/estudiantes/{alias}/historial`.

## Decisiones ya tomadas (no las vuelvas a discutir salvo que algo cambie de verdad)

- Gemma corre en un servicio aparte (Kaggle + ngrok), nunca on-device en esta versión.
- El audio nunca se guarda — ni temporalmente en disco de este backend, ni en la BD.
- El cálculo de palabras correctas por minuto y errores es 100% determinístico
  (distancia de edición), Gemma solo transcribe.
- `student_alias` es siempre un seudónimo — el frontend nunca debe mandar un nombre real.
