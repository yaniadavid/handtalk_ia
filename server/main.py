"""
=============================================================
  HandTalk AI - API Server
=============================================================

FastAPI server que expone:

  /api/health              GET  - Estado del servidor
  /api/model/info          GET  - Metadata del modelo ML
  /api/model/classes       GET  - Clases de senas disponibles
  /api/model/predict       POST - Predecir sena desde landmarks


Iniciar:
  uvicorn main:app --reload --host 0.0.0.0 --port 8000
========================================
"""

from contextlib import asynccontextmanager
from typing import Optional

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config import HOST, PORT
from telegram_service import telegram
from predictor import predictor
from signs_router import router as signs_router
from train_router import router as train_router
from hand_processor import hand_processor


# ========================
# LIFESPAN - carga el modelo al iniciar
# ========================

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("=" * 55)
    print(" Iniciando servidor...")
    print("=" * 55)
    try:
        predictor.load()
        print("[OK] Predictor listo.")
    except FileNotFoundError as e:
        print(f"[WARN] {e}")
        print("[WARN] El endpoint /api/model/predict no estara disponible.")
        print("[WARN] Ejecuta primero: cd ml && python training.py")

    try:
        hand_processor.load()
    except Exception as e:
        print(f"[WARN] HandProcessor no disponible: {e}")
        print("[WARN] El endpoint /api/train/capture no estara disponible.")

    print("=" * 55)
    yield
    print("[OK] Servidor detenido.")


# ========================
# APP
# ========================

app = FastAPI(
    title="AI API",
    description="API para clasificacion de lenguaje de senas y envio a Telegram",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(signs_router)
app.include_router(train_router)


# ========================
# SCHEMAS
# ========================

class PredictRequest(BaseModel):
    landmarks: list[float] = Field(
        ...,
        min_length=63,
        max_length=63,
        description=(
            "63 floats: 21 landmarks de la mano x [x_norm, y_norm, z]. "
            "Normalizacion: x_norm = lm.x - min_x, y_norm = lm.y - min_y."
        ),
        examples=[[0.0] * 63],
    )


class SendMessageRequest(BaseModel):
    text: str = Field(..., min_length=1, description="Texto del mensaje a enviar")
    chat_id: Optional[str] = Field(
        None,
        description="Chat ID destino. Si es null usa TELEGRAM_CHAT_ID del .env",
    )


# ========================
# RUTAS - General
# ========================

@app.get("/api/health", tags=["General"])
async def health():
    """Verifica que el servidor este corriendo."""
    return {
        "status": "ok",
        "model_loaded": predictor.is_loaded,
        "telegram_configured": None,
    }


# ========================
# RUTAS - Modelo ML
# ========================

@app.get("/api/model/info", tags=["Modelo"])
async def model_info():
    """
    Retorna metadata del modelo ML cargado:
    nombre, accuracy, F1, clases y resultados de todos los modelos evaluados.
    """
    if not predictor.is_loaded:
        raise HTTPException(
            status_code=503,
            detail="Modelo no disponible. Ejecuta primero: cd ml && python training.py",
        )
    return predictor.get_info()


@app.get("/api/model/classes", tags=["Modelo"])
async def model_classes():
    """Lista las clases de señas que el modelo puede reconocer."""
    if not predictor.is_loaded:
        raise HTTPException(status_code=503, detail="Modelo no disponible.")
    return {"classes": predictor.classes}


@app.post("/api/model/predict", tags=["Modelo"])
async def predict(request: PredictRequest):
    """
    Predice la seña a partir de los landmarks normalizados de la mano.

    **Entrada:** 63 floats con los landmarks extraidos por MediaPipe.
    - 21 landmarks x [x_norm, y_norm, z]
    - Normalizacion: x_norm = lm.x - min(x), y_norm = lm.y - min(y)

    **Salida:**
    - `label`      : Sena predicha (ej. "HOLA")
    - `confidence` : Probabilidad [0.0 - 1.0]
    - `accepted`   : True si confianza >= umbral configurado
    - `all_probs`  : Probabilidades de todas las clases
    """
    if not predictor.is_loaded:
        raise HTTPException(status_code=503, detail="Modelo no disponible.")
    try:
        result = predictor.predict(request.landmarks)
        return result
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


# ========================
# RUTAS - Telegram
# ========================

@app.post("/api/telegram/send", tags=["Telegram"])
async def send_telegram_message(request: SendMessageRequest):
    """
    Envia un mensaje de texto a Telegram.

    **Entrada:**
    - `text`    : Texto del mensaje (soporta HTML)
    - `chat_id` : (opcional) Chat destino. Si es null usa TELEGRAM_CHAT_ID del .env

    **Salida:**
    - `ok`   : True si se envió exitosamente
    - `error`: Mensaje de error si falla
    """
    try:
        response = await telegram.send_message(
            text=request.text,
            chat_id=request.chat_id
        )
        return {"ok": response.get("ok", False), "result": response}
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error Telegram: {str(e)}")


@app.get("/api/telegram/test", tags=["Telegram"])
async def test_telegram():
    """
    Verifica que el bot de Telegram este configurado y activo.
    """
    try:
        response = await telegram.get_bot_info()
        return response
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ========================
# RUNNER
# ========================

if __name__ == "__main__":
    uvicorn.run("main:app", host=HOST, port=PORT, reload=True)
