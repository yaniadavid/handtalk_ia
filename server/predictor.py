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
        self.model = None
        self.encoder = None
        self.scaler = None
        self.model_info: dict = {}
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

        self.model = joblib.load(model_path)
        self.encoder = joblib.load(encoder_path)
        self.scaler = joblib.load(scaler_path)

        if os.path.exists(metrics_path):
            with open(metrics_path, "r", encoding="utf-8") as f:
                self.model_info = json.load(f)

        self._loaded = True
        print(f"[OK] Modelo cargado: {self.model_info.get('mejor_modelo', 'Desconocido')}")
        print(f"[OK] Clases: {list(self.encoder.classes_)}")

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
        if not self._loaded:
            raise RuntimeError("Modelo no cargado. Llama a load() primero.")

        if len(landmarks) != 63:
            raise ValueError(
                f"Se esperaban 63 landmarks, se recibieron {len(landmarks)}. "
                "Formato: 21 landmarks x [x_norm, y_norm, z]."
            )

        features = np.array(landmarks, dtype=np.float32).reshape(1, -1)
        features_scaled = self.scaler.transform(features)

        prediction = self.model.predict(features_scaled)[0]
        label = self.encoder.inverse_transform([prediction])[0]

        confidence = 1.0
        all_probs = {}
        if hasattr(self.model, "predict_proba"):
            probabilities = self.model.predict_proba(features_scaled)[0]
            confidence = float(max(probabilities))
            all_probs = {
                cls: round(float(p), 4)
                for cls, p in zip(self.encoder.classes_, probabilities)
            }

        return {
            "label": label,
            "confidence": round(confidence, 4),
            "accepted": confidence >= CONFIDENCE_THRESHOLD,
            "all_probs": all_probs,
        }

    def get_info(self) -> dict:
        """Retorna metadata del modelo cargado."""
        if not self._loaded:
            raise RuntimeError("Modelo no cargado. Llama a load() primero.")
        return {
            "model_name": self.model_info.get("mejor_modelo", "Desconocido"),
            "accuracy": self.model_info.get("mejor_accuracy", 0),
            "f1_score": self.model_info.get("mejor_f1", 0),
            "classes": list(self.encoder.classes_),
            "num_classes": len(self.encoder.classes_),
            "confidence_threshold": CONFIDENCE_THRESHOLD,
            "all_results": self.model_info.get("resultados", []),
        }

    @property
    def classes(self) -> list:
        if not self._loaded:
            raise RuntimeError("Modelo no cargado.")
        return list(self.encoder.classes_)

    @property
    def is_loaded(self) -> bool:
        return self._loaded


# Instancia global del predictor (cargada al iniciar el servidor)
predictor = SignPredictor()
