"""
=============================================================
  HandTalk AI - Modulo de Prediccion
=============================================================

Carga el mejor modelo entrenado (model.pkl) y expone una
interfaz de prediccion a partir de landmarks de la mano.

NO incluye computer vision. Recibe los 63 valores de landmarks
(21 puntos x 3 coordenadas) ya extraidos por el cliente.

El cliente (frontend o CV) es responsable de:
  1. Capturar el frame de la camara
  2. Detectar la mano con MediaPipe
  3. Extraer y normalizar los landmarks
  4. Enviar los 63 floats a este modulo para predecir

USO:
  predictor = SignPredictor(model_dir="../ml/model")
  predictor.load()
  result = predictor.predict(landmarks_list)
=============================================================
"""

import os
import json
import threading
import numpy as np
import joblib
from config import MODEL_DIR, CONFIDENCE_THRESHOLD


class SignPredictor:
    """
    Wrapper del modelo ML entrenado para clasificacion de senas.

    Entrada: lista de 63 floats representando los landmarks normalizados
             de una mano (21 landmarks x [x-min_x, y-min_y, z]).

    Salida: etiqueta predicha y nivel de confianza.
    """

    def __init__(self, model_dir: str = MODEL_DIR):
        self.model_dir = model_dir
        self.model_info: dict = {}
        self._lock = threading.Lock()
        self._model = None
        self._encoder = None
        self._scaler = None
        self._loaded = False

    def load(self) -> None:
        """Carga model.pkl, label_encoder.pkl, scaler.pkl y metrics.json."""
        model_path = os.path.join(self.model_dir, "model.pkl")
        encoder_path = os.path.join(self.model_dir, "label_encoder.pkl")
        scaler_path = os.path.join(self.model_dir, "scaler.pkl")
        metrics_path = os.path.join(self.model_dir, "metrics.json")

        missing = [
            f"{name}: {path}"
            for name, path in [
                ("model.pkl", model_path),
                ("label_encoder.pkl", encoder_path),
                ("scaler.pkl", scaler_path),
            ]
            if not os.path.exists(path)
        ]
        if missing:
            raise FileNotFoundError(
                f"Archivos de modelo no encontrados: {', '.join(missing)}"
            )

        # Cargar fuera del lock (I/O lento) para no bloquear predicciones
        model   = joblib.load(model_path)
        encoder = joblib.load(encoder_path)
        scaler  = joblib.load(scaler_path)

        model_info: dict = {}
        if os.path.exists(metrics_path):
            with open(metrics_path, "r", encoding="utf-8") as f:
                model_info = json.load(f)

        # Swap atómico dentro del lock: nunca hay estado mixto
        with self._lock:
            self._model   = model
            self._encoder = encoder
            self._scaler  = scaler
            self.model_info = model_info
            self._loaded  = True

        print(f"[OK] Modelo cargado: {self.model_info.get('mejor_modelo', 'Desconocido')}")
        print(f"[OK] Clases: {list(self._encoder.classes_)}")

    def predict(self, landmarks: list) -> dict:
        """
        Predice la sena a partir de los landmarks normalizados.

        Args:
            landmarks: Lista de 63 floats (21 landmarks x [x, y, z] normalizados).
                       Misma normalizacion que en collect_dataset:
                         x_norm = lm.x - min_x
                         y_norm = lm.y - min_y
                         z      = lm.z (sin normalizar)

        Returns:
            dict con:
              - label      (str)   : Etiqueta de la sena predicha
              - confidence (float) : Probabilidad de la prediccion [0.0, 1.0]
              - accepted   (bool)  : True si confianza >= CONFIDENCE_THRESHOLD
              - all_probs  (dict)  : Probabilidades de todas las clases
        """
        # Capturar referencias atómicamente para que model/encoder/scaler sean consistentes
        with self._lock:
            if not self._loaded:
                raise RuntimeError("Modelo no cargado. Llama a load() primero.")
            model, encoder, scaler = self._model, self._encoder, self._scaler

        if len(landmarks) != 63:
            raise ValueError(
                f"Se esperaban 63 landmarks, se recibieron {len(landmarks)}. "
                "Formato: 21 landmarks x [x_norm, y_norm, z]."
            )

        features = np.array(landmarks, dtype=np.float32).reshape(1, -1)
        features_scaled = scaler.transform(features)

        prediction = model.predict(features_scaled)[0]
        label = encoder.inverse_transform([prediction])[0]

        confidence = 1.0
        all_probs = {}
        if hasattr(model, "predict_proba"):
            probabilities = model.predict_proba(features_scaled)[0]
            confidence = float(max(probabilities))
            all_probs = {
                cls: round(float(p), 4)
                for cls, p in zip(encoder.classes_, probabilities)
            }

        return {
            "label": label,
            "confidence": round(confidence, 4),
            "accepted": confidence >= CONFIDENCE_THRESHOLD,
            "all_probs": all_probs,
        }

    def get_info(self) -> dict:
        """Retorna metadata del modelo cargado."""
        with self._lock:
            if not self._loaded:
                raise RuntimeError("Modelo no cargado. Llama a load() primero.")
            classes = list(self._encoder.classes_)
            info = self.model_info
        return {
            "model_name": info.get("mejor_modelo", "Desconocido"),
            "accuracy": info.get("mejor_accuracy", 0),
            "f1_score": info.get("mejor_f1", 0),
            "classes": classes,
            "num_classes": len(classes),
            "confidence_threshold": CONFIDENCE_THRESHOLD,
            "all_results": info.get("resultados", []),
        }

    @property
    def classes(self) -> list:
        with self._lock:
            if not self._loaded:
                raise RuntimeError("Modelo no cargado.")
            return list(self._encoder.classes_)

    @property
    def is_loaded(self) -> bool:
        with self._lock:
            return self._loaded


# Instancia global del predictor (cargada al iniciar el servidor)
predictor = SignPredictor()
