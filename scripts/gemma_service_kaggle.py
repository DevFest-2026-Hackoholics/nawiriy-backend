"""Pegar esto en una celda del notebook de Kaggle (GPU activada, Internet: On).

Expone el único endpoint que el Backend Central consume para transcripción:
  POST /transcribir   (audio multipart + texto_esperado) -> {"transcripcion", "model_id"}
  GET  /health         -> {"model_loaded", "busy"}

La generación de textos de práctica ya no pasa por aquí: usa la API de
Gemini directamente desde el backend central (texto puro, no necesita GPU
y no debe competir por este mismo cupo de "una petición a la vez").

Revisen la tarjeta del modelo en Hugging Face para la forma EXACTA en que su
processor espera el audio — esto es un esqueleto, no asuman que corre tal cual
sin ajustar según la versión real de Gemma que carguen.
"""
import tempfile
import threading

from fastapi import FastAPI, UploadFile, Form

MODEL_ID = "google/gemma-4-E2B-it"  # confirmar nombre exacto en Hugging Face

_lock = threading.Lock()
_busy = False
_model_loaded = False
# processor, model = cargar_modelo()  # completar con transformers/HF según la tarjeta del modelo
_model_loaded = True  # cambiar una vez que el modelo cargue de verdad

app = FastAPI()


@app.get("/health")
def health():
    return {"model_loaded": _model_loaded, "busy": _busy, "model_id": MODEL_ID}


@app.post("/transcribir")
async def transcribir(audio: UploadFile, texto_esperado: str = Form(...)):
    global _busy
    if _busy:
        from fastapi import HTTPException
        raise HTTPException(status_code=429, detail="modelo ocupado")
    with _lock:
        _busy = True
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
                tmp.write(await audio.read())
                tmp.flush()
                # inputs = processor(audio=tmp.name, text=texto_esperado, return_tensors="pt").to("cuda")
                # out = model.generate(**inputs, max_new_tokens=200)
                # transcripcion = processor.decode(out[0], skip_special_tokens=True)
                transcripcion = "TODO: reemplazar con la inferencia real de Gemma"
            return {"transcripcion": transcripcion, "model_id": MODEL_ID}
        finally:
            _busy = False


# --- Levantar el servidor y exponerlo con ngrok (correr en la siguiente celda) ---
# from pyngrok import ngrok
# import uvicorn, threading
# ngrok.set_auth_token("TU_NGROK_TOKEN")
# print("URL pública:", ngrok.connect(8000))
# threading.Thread(target=lambda: uvicorn.run(app, host="0.0.0.0", port=8000), daemon=True).start()
