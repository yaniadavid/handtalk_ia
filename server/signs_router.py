"""
CRUD de Señas
=============
Gestiona el catálogo de señas reconocidas por el sistema.
Persiste en /app/data/signs.json dentro del contenedor.

Rutas:
  GET    /api/signs           - Listar todas las señas
  POST   /api/signs           - Crear una seña
  GET    /api/signs/{sign_id} - Obtener una seña
  PUT    /api/signs/{sign_id} - Actualizar una seña
  DELETE /api/signs/{sign_id} - Eliminar una seña
"""

import json
import os
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "signs.json")


# ========================
# SCHEMAS
# ========================

class SignBase(BaseModel):
    name: str = Field(..., min_length=1, description="Etiqueta de la seña (ej: HOLA)")
    description: Optional[str] = Field(None, description="Descripción de la seña")
    category: Optional[str] = Field(None, description="Categoría (ej: Saludos, Números)")


class SignCreate(SignBase):
    pass


class SignUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1)
    description: Optional[str] = None
    category: Optional[str] = None


class Sign(SignBase):
    id: str
    created_at: str
    updated_at: str


# ========================
# PERSISTENCIA
# ========================

def _load() -> dict:
    os.makedirs(os.path.dirname(DATA_PATH), exist_ok=True)
    if not os.path.exists(DATA_PATH):
        _save({})
        return {}
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def _save(data: dict) -> None:
    os.makedirs(os.path.dirname(DATA_PATH), exist_ok=True)
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# ========================
# ROUTER
# ========================

router = APIRouter(prefix="/api/signs", tags=["Señas"])


@router.get("", response_model=list[Sign])
def list_signs():
    """Retorna todas las señas ordenadas por nombre."""
    data = _load()
    signs = list(data.values())
    signs.sort(key=lambda s: s["name"])
    return signs


@router.post("", response_model=Sign, status_code=201)
def create_sign(body: SignCreate):
    """Crea una nueva seña. El nombre debe ser único."""
    data = _load()

    # Validar unicidad de nombre (case-insensitive)
    if any(s["name"].upper() == body.name.upper() for s in data.values()):
        raise HTTPException(status_code=409, detail=f"Ya existe una seña con el nombre '{body.name}'.")

    now = datetime.utcnow().isoformat()
    sign_id = str(uuid.uuid4())
    sign = {
        "id": sign_id,
        "name": body.name.upper(),
        "description": body.description,
        "category": body.category,
        "created_at": now,
        "updated_at": now,
    }
    data[sign_id] = sign
    _save(data)
    return sign


@router.get("/{sign_id}", response_model=Sign)
def get_sign(sign_id: str):
    """Retorna una seña por su ID."""
    data = _load()
    if sign_id not in data:
        raise HTTPException(status_code=404, detail="Seña no encontrada.")
    return data[sign_id]


@router.put("/{sign_id}", response_model=Sign)
def update_sign(sign_id: str, body: SignUpdate):
    """Actualiza los campos enviados de una seña. Los campos omitidos no cambian."""
    data = _load()
    if sign_id not in data:
        raise HTTPException(status_code=404, detail="Seña no encontrada.")

    sign = data[sign_id]

    if body.name is not None:
        new_name = body.name.upper()
        # Validar unicidad excluyendo la seña actual
        if any(s["name"].upper() == new_name and s["id"] != sign_id for s in data.values()):
            raise HTTPException(status_code=409, detail=f"Ya existe una seña con el nombre '{body.name}'.")
        sign["name"] = new_name

    if body.description is not None:
        sign["description"] = body.description

    if body.category is not None:
        sign["category"] = body.category

    sign["updated_at"] = datetime.utcnow().isoformat()
    data[sign_id] = sign
    _save(data)
    return sign


@router.delete("/{sign_id}", status_code=204)
def delete_sign(sign_id: str):
    """Elimina una seña por su ID."""
    data = _load()
    if sign_id not in data:
        raise HTTPException(status_code=404, detail="Seña no encontrada.")
    del data[sign_id]
    _save(data)
