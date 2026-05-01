"""
Servicio de entrenamiento dinámico
===================================
Permite agregar señas nuevas y eliminar señas existentes
reentrenando el modelo KNN sin reiniciar el servidor.

Fuentes de datos:
  - /app/dataset/data.csv     -> dataset original (read-only)
  - /app/data/extra.csv       -> muestras nuevas agregadas via API
  - /app/data/deleted.json    -> señas eliminadas (filtro sobre original)

Modelo resultante se guarda en /ml/model/ (mismo que usa el predictor).
"""

import csv
import json
import math
import os
import threading
from datetime import datetime

import joblib
import numpy as np
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import accuracy_score, f1_score

# ── Rutas ─────────────────────────────────────────────────────────────────────
ORIGINAL_DATASET = "/app/dataset/data.csv"
EXTRA_DATASET    = "/app/data/extra.csv"
DELETED_FILE     = "/app/data/deleted.json"
MODEL_DIR        = os.getenv("MODEL_DIR", "../ml/model")

MODEL_PATH   = os.path.join(MODEL_DIR, "model.pkl")
ENCODER_PATH = os.path.join(MODEL_DIR, "label_encoder.pkl")
SCALER_PATH  = os.path.join(MODEL_DIR, "scaler.pkl")
METRICS_PATH = os.path.join(MODEL_DIR, "metrics.json")

MIN_SAMPLES_PER_CLASS = 30

# ── Augmentación (igual que training.py) ──────────────────────────────────────
_AUG_COPIES      = 4
_AUG_NOISE_STD   = 0.012
_AUG_SCALE_RANGE = (0.85, 1.15)
_AUG_ROT_DEG     = 20
_AUG_TRANS_RANGE = (-0.05, 0.05)


def _mat(row):
    return np.array(row, dtype=np.float32).reshape(21, 3)


def _flat(mat):
    return mat.flatten().tolist()


def _mirror_x(mat):
    """Invierte coordenadas X alrededor del máximo (simula mano contraria)."""
    out = mat.copy()
    out[:, 0] = mat[:, 0].max() - mat[:, 0]
    return out


def _aug_noise(mat, rng):
    noise = rng.normal(0, _AUG_NOISE_STD, mat.shape).astype(np.float32)
    noise[:, 2] = 0
    return mat + noise


def _aug_scale(mat, rng):
    out = mat.copy()
    out[:, :2] *= rng.uniform(*_AUG_SCALE_RANGE)
    return out


def _aug_rotate(mat, rng):
    angle = math.radians(rng.uniform(-_AUG_ROT_DEG, _AUG_ROT_DEG))
    ca, sa = math.cos(angle), math.sin(angle)
    out = mat.copy()
    cx, cy = mat[:, 0].mean(), mat[:, 1].mean()
    x, y = mat[:, 0] - cx, mat[:, 1] - cy
    out[:, 0] = ca * x - sa * y + cx
    out[:, 1] = sa * x + ca * y + cy
    return out


def _aug_translate(mat, rng):
    out = mat.copy()
    out[:, 0] += rng.uniform(*_AUG_TRANS_RANGE)
    out[:, 1] += rng.uniform(*_AUG_TRANS_RANGE)
    return out


def _balancear(X: np.ndarray, y: np.ndarray, seed: int = 42) -> tuple[np.ndarray, np.ndarray]:
    """
    Oversampling de clases minoritarias mediante augmentación hasta igualar
    la clase mayoritaria. Garantiza que KNN no favorezca clases con más muestras.

    Ejemplo: original=1000 muestras, nueva_seña=200 → genera 800 extras para la nueva.
    """
    rng = np.random.default_rng(seed)
    funcs = [_aug_noise, _aug_scale, _aug_rotate, _aug_translate]

    classes, counts = np.unique(y, return_counts=True)
    target = int(counts.max())

    X_out, y_out = [X], [y]

    for cls, n in zip(classes, counts):
        if n >= target:
            continue

        needed = target - n
        X_cls  = X[y == cls]
        batch  = []

        while len(batch) < needed:
            row = X_cls[rng.integers(0, n)]
            mat = _mat(row)
            n_funcs = rng.integers(1, len(funcs) + 1)
            for idx in rng.choice(len(funcs), size=n_funcs, replace=False):
                mat = funcs[idx](mat, rng)
            batch.append(_flat(mat))

        X_out.append(np.array(batch, dtype=np.float32))
        y_out.append(np.full(needed, cls))

    X_final = np.vstack(X_out)
    y_final = np.concatenate(y_out)
    idx = rng.permutation(len(X_final))
    return X_final[idx], y_final[idx]


def _augmentar(X, y, seed=42):
    rng = np.random.default_rng(seed)
    funcs = [_aug_noise, _aug_scale, _aug_rotate, _aug_translate]
    X_out, y_out = [X], [y]
    for _ in range(_AUG_COPIES):
        batch = []
        for row in X:
            mat = _mat(row)
            for idx in rng.choice(len(funcs), size=rng.integers(1, len(funcs) + 1), replace=False):
                mat = funcs[idx](mat, rng)
            batch.append(_flat(mat))
        X_out.append(np.array(batch, dtype=np.float32))
        y_out.append(y)
    X_final = np.vstack(X_out)
    y_final = np.concatenate(y_out)
    idx = rng.permutation(len(X_final))
    return X_final[idx], y_final[idx]


# ── I/O del dataset ───────────────────────────────────────────────────────────

def _leer_csv(path: str) -> tuple[list, list]:
    """Devuelve (labels, features) desde un CSV con header label,f0..f62."""
    labels, features = [], []
    if not os.path.exists(path):
        return labels, features
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        next(reader, None)  # skip header
        for row in reader:
            if len(row) < 64:
                continue
            labels.append(row[0].strip().upper())
            features.append([float(v) for v in row[1:64]])
    return labels, features


def _cargar_dataset(deleted: set) -> tuple[np.ndarray, np.ndarray]:
    """Carga y fusiona original + extra, filtrando señas eliminadas."""
    labels_orig, feat_orig = _leer_csv(ORIGINAL_DATASET)
    labels_extra, feat_extra = _leer_csv(EXTRA_DATASET)

    all_labels = labels_orig + labels_extra
    all_features = feat_orig + feat_extra

    X, y = [], []
    for label, feat in zip(all_labels, all_features):
        if label not in deleted:
            X.append(feat)
            y.append(label)

    if not X:
        raise ValueError("El dataset combinado está vacío.")

    return np.array(X, dtype=np.float32), np.array(y)


# ── Extra dataset helpers ─────────────────────────────────────────────────────

EXTRA_HEADER = (
    "label,"
    + ",".join(
        f"{c}{i}" for i in range(21) for c in ("x", "y", "z")
    )
    + "\n"
)


def _init_extra():
    os.makedirs(os.path.dirname(EXTRA_DATASET), exist_ok=True)
    if not os.path.exists(EXTRA_DATASET):
        with open(EXTRA_DATASET, "w", encoding="utf-8") as f:
            f.write(EXTRA_HEADER)


def append_samples(name: str, samples: list[list[float]]) -> int:
    """Agrega muestras al dataset extra. Devuelve total de filas agregadas."""
    _init_extra()
    name = name.strip().upper()
    with open(EXTRA_DATASET, "a", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        for s in samples:
            writer.writerow([name] + s)
    return len(samples)


def remove_extra_samples(name: str) -> int:
    """Elimina todas las filas del dataset extra para esa seña. Devuelve filas eliminadas."""
    _init_extra()
    name = name.strip().upper()
    kept, removed = [], 0
    with open(EXTRA_DATASET, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        for row in reader:
            if row and row[0].strip().upper() == name:
                removed += 1
            else:
                kept.append(row)
    with open(EXTRA_DATASET, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        if header:
            writer.writerow(header)
        writer.writerows(kept)
    return removed


def count_extra_samples(name: str) -> int:
    """Cuenta muestras en el dataset extra para una seña."""
    _init_extra()
    name = name.strip().upper()
    count = 0
    with open(EXTRA_DATASET, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        next(reader, None)
        for row in reader:
            if row and row[0].strip().upper() == name:
                count += 1
    return count


def get_extra_classes() -> dict[str, int]:
    """Devuelve {nombre_seña: cantidad_muestras} del dataset extra."""
    _init_extra()
    counts: dict[str, int] = {}
    with open(EXTRA_DATASET, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        next(reader, None)
        for row in reader:
            if row:
                lbl = row[0].strip().upper()
                counts[lbl] = counts.get(lbl, 0) + 1
    return counts


# ── Lista de señas eliminadas ─────────────────────────────────────────────────

def _load_deleted() -> set:
    if not os.path.exists(DELETED_FILE):
        return set()
    with open(DELETED_FILE, "r", encoding="utf-8") as f:
        return set(json.load(f))


def _save_deleted(deleted: set):
    os.makedirs(os.path.dirname(DELETED_FILE), exist_ok=True)
    with open(DELETED_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(deleted), f)


def add_to_deleted(name: str):
    deleted = _load_deleted()
    deleted.add(name.strip().upper())
    _save_deleted(deleted)


def remove_from_deleted(name: str):
    deleted = _load_deleted()
    deleted.discard(name.strip().upper())
    _save_deleted(deleted)


def get_deleted() -> set:
    return _load_deleted()


# ── Estado del entrenamiento ──────────────────────────────────────────────────

_status: dict = {"state": "idle", "message": "Sin entrenamientos aún.", "started_at": None, "finished_at": None, "classes": []}
_lock = threading.Lock()
_training_thread: threading.Thread | None = None


def get_status() -> dict:
    with _lock:
        return dict(_status)


def _set_status(**kwargs):
    with _lock:
        _status.update(kwargs)


# ── Pipeline de entrenamiento ─────────────────────────────────────────────────

def _train_pipeline():
    from predictor import predictor  # import aquí para evitar circular

    _set_status(state="training", message="Cargando dataset...", started_at=datetime.utcnow().isoformat(), finished_at=None)

    try:
        deleted = _load_deleted()
        X, y = _cargar_dataset(deleted)

        # Verificar mínimo de muestras por clase
        clases, counts = np.unique(y, return_counts=True)
        insuficientes = [f"{c}({n})" for c, n in zip(clases, counts) if n < MIN_SAMPLES_PER_CLASS]
        if insuficientes:
            raise ValueError(
                f"Muestras insuficientes (mín {MIN_SAMPLES_PER_CLASS}): {', '.join(insuficientes)}"
            )

        encoder = LabelEncoder()
        y_enc = encoder.fit_transform(y)

        # Agregar copias espejadas (igual que training.py original: simula mano contraria)
        _set_status(message=f"Agregando espejo a {len(X)} muestras de {len(clases)} clases...")
        X_esp = np.array([_flat(_mirror_x(_mat(r))) for r in X], dtype=np.float32)
        X_all = np.vstack([X, X_esp])
        y_all = np.concatenate([y_enc, y_enc])

        _set_status(message=f"Escalando {len(X_all)} muestras (originales + espejo)...")
        scaler = StandardScaler().fit(X_all)
        X_sc  = scaler.transform(X_all)

        _set_status(message=f"Augmentando {len(X_sc)} muestras...")
        X_aug, y_aug = _augmentar(X_sc, y_all)

        _set_status(message=f"Entrenando KNN con {len(X_aug)} muestras augmentadas...")

        model = KNeighborsClassifier(n_neighbors=5, weights="distance", metric="euclidean")
        model.fit(X_aug, y_aug)

        # Métricas en datos sin augmentar
        y_pred = model.predict(X_sc)
        acc = float(accuracy_score(y_all, y_pred))
        f1  = float(f1_score(y_all, y_pred, average="weighted", zero_division=0))

        # Guardar
        os.makedirs(MODEL_DIR, exist_ok=True)
        joblib.dump(model,   MODEL_PATH)
        joblib.dump(encoder, ENCODER_PATH)
        joblib.dump(scaler,  SCALER_PATH)

        metrics = {
            "mejor_modelo":   "KNN",
            "mejor_accuracy": acc,
            "mejor_f1":       f1,
            "clases":         list(encoder.classes_),
            "muestras_total": int(len(X)),
            "entrenado_en":   datetime.utcnow().isoformat(),
        }
        with open(METRICS_PATH, "w", encoding="utf-8") as mf:
            json.dump(metrics, mf, indent=2, ensure_ascii=False)

        # Recargar predictor en memoria
        predictor.load()

        _set_status(
            state="done",
            message=f"Entrenamiento completado. Accuracy={acc:.4f} F1={f1:.4f}. Clases: {list(encoder.classes_)}",
            finished_at=datetime.utcnow().isoformat(),
            classes=list(encoder.classes_),
        )

    except Exception as e:
        _set_status(state="error", message=str(e), finished_at=datetime.utcnow().isoformat())


def start_training() -> bool:
    """Inicia entrenamiento en background. Devuelve False si ya hay uno en curso."""
    global _training_thread
    with _lock:
        if _status["state"] == "training":
            return False
        # Reservar el estado dentro del lock para evitar race condition
        _status["state"] = "training"
        _status["message"] = "En cola..."
        _status["started_at"] = datetime.utcnow().isoformat()
        _status["finished_at"] = None
    _training_thread = threading.Thread(target=_train_pipeline, daemon=True)
    _training_thread.start()
    return True
