"""
Router de entrenamiento dinámico
=================================
Permite agregar y eliminar señas del modelo ML en tiempo real.

Rutas:
  GET    /api/train/status              - Estado del entrenamiento en curso
  GET    /api/train/signs               - Señas disponibles (modelo + extras - eliminadas)
  POST   /api/train/capture             - Recibe imagen, extrae landmarks y guarda muestra
  POST   /api/train/run                 - Dispara entrenamiento con muestras ya acumuladas
  POST   /api/train/sign                - Agregar muestras de landmarks y reentrenar
  DELETE /api/train/sign/{name}         - Eliminar una seña del modelo y reentrenar
  POST   /api/train/sign/{name}/restore - Restaurar una seña eliminada y reentrenar
"""

import csv
import os

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

import trainer
from hand_processor import hand_processor

router = APIRouter(prefix="/api/train", tags=["Entrenamiento"])

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}

ORIGINAL_DATASET = "/app/dataset/data.csv"


# ── Helpers ───────────────────────────────────────────────────────────────────

def _original_classes() -> dict[str, int]:
    """Devuelve {nombre: count} de clases en el dataset original."""
    counts: dict[str, int] = {}
    if not os.path.exists(ORIGINAL_DATASET):
        return counts
    with open(ORIGINAL_DATASET, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        next(reader, None)
        for row in reader:
            if row:
                lbl = row[0].strip().upper()
                counts[lbl] = counts.get(lbl, 0) + 1
    return counts


# ── Schemas ───────────────────────────────────────────────────────────────────

class AddSignRequest(BaseModel):
    name: str = Field(..., min_length=1, description="Nombre de la seña (ej: GRACIAS)")
    samples: list[list[float]] = Field(
        ...,
        min_length=1,
        description="Lista de muestras. Cada muestra: 63 floats (21 landmarks x [x,y,z]).",
    )

    model_config = {"json_schema_extra": {"example": {"name": "GRACIAS", "samples": [[0.0] * 63]}}}


# ── Rutas ─────────────────────────────────────────────────────────────────────

@router.post("/capture")
async def capture_sample(
    name: str = Form(..., description="Nombre de la seña (ej: GRACIAS)"),
    image: UploadFile = File(..., description="Frame de la cámara en JPEG, PNG o WebP"),
):
    """
    Recibe un frame de cámara, extrae los landmarks con MediaPipe y guarda
    la muestra en el dataset de entrenamiento.

    - **name**: nombre de la seña que se está capturando
    - **image**: imagen del frame (JPEG / PNG / WebP)

    Devuelve los 63 landmarks extraídos y el total acumulado para esa seña.
    No lanza entrenamiento — acumula muestras hasta que llames a `POST /api/train/run`.
    """
    if not hand_processor.is_loaded:
        raise HTTPException(status_code=503, detail="HandProcessor no disponible.")

    if image.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"Tipo de imagen no soportado: {image.content_type}. Usa JPEG, PNG o WebP.",
        )

    image_bytes = await image.read()
    if len(image_bytes) == 0:
        raise HTTPException(status_code=422, detail="La imagen está vacía.")

    landmarks = hand_processor.extract_landmarks(image_bytes)
    if landmarks is None:
        raise HTTPException(status_code=422, detail="No se detectó ninguna mano en la imagen.")

    name = name.strip().upper()

    deleted = trainer.get_deleted()
    if name in deleted:
        trainer.remove_from_deleted(name)

    trainer.append_samples(name, [landmarks])
    total = trainer.count_extra_samples(name)

    return {
        "sign": name,
        "landmarks": landmarks,
        "total_samples": total,
    }


@router.post("/reset", status_code=202)
def reset_to_original():
    """
    Elimina todas las muestras extra y las señas borradas,
    luego reentrena usando únicamente el dataset original.
    Equivale a volver al modelo inicial.
    """
    # Vaciar extra.csv
    trainer._init_extra()
    with open(trainer.EXTRA_DATASET, "w", encoding="utf-8") as f:
        f.write(trainer.EXTRA_HEADER)

    # Vaciar deleted.json
    trainer._save_deleted(set())

    started = trainer.start_training()
    if not started:
        raise HTTPException(status_code=409, detail="Ya hay un entrenamiento en curso.")

    return {"message": "Reset iniciado. El modelo volverá a los valores originales."}


@router.post("/run", status_code=202)
def run_training():
    """
    Dispara el reentrenamiento con todas las muestras ya acumuladas via `/api/train/capture`.

    Úsalo cuando hayas capturado suficientes frames (mínimo 30 por seña nueva)
    y quieras que el modelo las incorpore. Corre en background.
    Consulta `/api/train/status` para saber cuándo terminó.
    """
    extra = trainer.get_extra_classes()
    if not extra:
        raise HTTPException(
            status_code=409,
            detail="No hay muestras nuevas acumuladas. Usa POST /api/train/capture primero.",
        )

    started = trainer.start_training()
    if not started:
        raise HTTPException(status_code=409, detail="Ya hay un entrenamiento en curso.")

    return {
        "message": "Entrenamiento iniciado.",
        "signs_in_queue": extra,
    }


@router.get("/status")
def training_status():
    """
    Estado actual del entrenamiento.

    - **state**: `idle` | `training` | `done` | `error`
    - **message**: descripción del estado o error
    - **classes**: clases del modelo tras el último entrenamiento exitoso
    """
    return trainer.get_status()


@router.get("/signs")
def list_trainable_signs():
    """
    Lista todas las señas disponibles en el sistema:
    - `source`: `original` | `extra` | `both`
    - `samples`: total de muestras
    - `deleted`: si está eliminada del modelo actualmente
    """
    original = _original_classes()
    extra    = trainer.get_extra_classes()
    deleted  = trainer.get_deleted()

    all_names = set(original) | set(extra)
    result = []
    for name in sorted(all_names):
        orig_count  = original.get(name, 0)
        extra_count = extra.get(name, 0)
        if orig_count > 0 and extra_count > 0:
            source = "both"
        elif orig_count > 0:
            source = "original"
        else:
            source = "extra"
        result.append({
            "name":    name,
            "samples": orig_count + extra_count,
            "source":  source,
            "deleted": name in deleted,
        })
    return result


@router.post("/sign", status_code=202)
def add_sign(body: AddSignRequest):
    """
    Agrega muestras de landmarks para una seña y lanza el reentrenamiento.

    - Mínimo **30 muestras** por clase para entrenar (entre todas las fuentes).
    - Si la seña ya existe, las muestras se **acumulan** a las anteriores.
    - El reentrenamiento corre en background; consulta `/api/train/status`.

    **Cada muestra**: lista de 63 floats — 21 landmarks x [x_norm, y_norm, z].
    """
    for i, sample in enumerate(body.samples):
        if len(sample) != 63:
            raise HTTPException(
                status_code=422,
                detail=f"Muestra {i} tiene {len(sample)} valores, se esperan 63.",
            )

    name = body.name.strip().upper()

    # Si estaba eliminada, restaurarla automáticamente
    deleted = trainer.get_deleted()
    if name in deleted:
        trainer.remove_from_deleted(name)

    added = trainer.append_samples(name, body.samples)
    total = trainer.count_extra_samples(name)

    started = trainer.start_training()
    return {
        "message":         f"{added} muestras agregadas para '{name}'. Total extra: {total}.",
        "training_started": started,
        "sign":            name,
    }


@router.delete("/sign/{name}", status_code=202)
def delete_sign(name: str):
    """
    Elimina una seña del modelo y lanza el reentrenamiento.

    - Si la seña tiene muestras en el dataset **extra**, se borran.
    - Si está en el dataset **original**, se marca como eliminada (filtro permanente).
    - El modelo reentrenado ya no reconocerá esa seña.
    """
    name = name.strip().upper()

    original = _original_classes()
    extra    = trainer.get_extra_classes()

    if name not in original and name not in extra:
        raise HTTPException(status_code=404, detail=f"La seña '{name}' no existe en ningún dataset.")

    removed_extra = trainer.remove_extra_samples(name)

    if name in original:
        trainer.add_to_deleted(name)

    started = trainer.start_training()
    return {
        "message":          f"Seña '{name}' eliminada. Muestras extra borradas: {removed_extra}.",
        "in_original":      name in original,
        "training_started": started,
    }


@router.post("/sign/{name}/restore", status_code=202)
def restore_sign(name: str):
    """
    Restaura una seña previamente eliminada del dataset original y reentrena.
    Solo aplica a señas del dataset original que fueron eliminadas con DELETE.
    """
    name = name.strip().upper()

    original = _original_classes()
    if name not in original:
        raise HTTPException(status_code=404, detail=f"'{name}' no está en el dataset original.")

    deleted = trainer.get_deleted()
    if name not in deleted:
        raise HTTPException(status_code=409, detail=f"'{name}' no está marcada como eliminada.")

    trainer.remove_from_deleted(name)
    started = trainer.start_training()
    return {
        "message":          f"Seña '{name}' restaurada al modelo.",
        "training_started": started,
    }
