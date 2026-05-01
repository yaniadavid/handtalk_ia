"""
Procesador de imágenes con MediaPipe
======================================
Singleton que carga el HandLandmarker una sola vez al iniciar el servidor
y expone extract_landmarks() para obtener los 63 floats normalizados
a partir de los bytes crudos de una imagen JPEG/PNG.

Misma normalización que el frontend:
  x_norm = lm.x - min(x)
  y_norm = lm.y - min(y)
  z      = lm.z  (sin normalizar)
"""

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision

HAND_MODEL_PATH = "/app/hand_landmarker.task"


class HandProcessor:
    def __init__(self):
        self._landmarker = None

    def load(self) -> None:
        base_options = mp_python.BaseOptions(model_asset_path=HAND_MODEL_PATH)
        options = mp_vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=mp_vision.RunningMode.IMAGE,
            num_hands=1,
            min_hand_detection_confidence=0.5,
            min_hand_presence_confidence=0.5,
        )
        self._landmarker = mp_vision.HandLandmarker.create_from_options(options)
        print("[OK] HandProcessor listo.")

    @property
    def is_loaded(self) -> bool:
        return self._landmarker is not None

    def extract_landmarks(self, image_bytes: bytes) -> list[float] | None:
        """
        Recibe bytes de una imagen (JPEG/PNG) y devuelve 63 floats normalizados
        o None si no se detecta ninguna mano.
        """
        nparr = np.frombuffer(image_bytes, np.uint8)
        img_bgr = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img_bgr is None:
            return None

        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=img_rgb)

        result = self._landmarker.detect(mp_image)

        if not result.hand_landmarks:
            return None

        hand = result.hand_landmarks[0]

        min_x = min(lm.x for lm in hand)
        min_y = min(lm.y for lm in hand)

        landmarks = []
        for lm in hand:
            landmarks.append(lm.x - min_x)
            landmarks.append(lm.y - min_y)
            landmarks.append(lm.z)

        return landmarks


hand_processor = HandProcessor()
