"""
=============================================================
  Inferencia en Tiempo Real
=============================================================

Carga el modelo entrenado (model.pkl) y realiza predicciones
en tiempo real usando la camara.

Muestra:
  - Palabra detectada
  - Nivel de confianza
  - Mensaje acumulado

Controles:
  - ESPACIO  = Agregar palabra detectada al mensaje
  - BACKSPACE = Borrar ultima palabra del mensaje
  - ENTER    = Enviar mensaje (imprime en consola, listo para Telegram)
  - R        = Resetear mensaje
  - Q        = Salir

USO:
  python training.py

REQUIERE:
  - model/model.pkl
  - model/label_encoder.pkl
  - model/scaler.pkl
  - hand_landmarker.task
=============================================================
"""

import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import joblib
import os
import sys
import time
import json

# ========================
# CONFIGURACION
# ========================
MODEL_DIR = "model_test"
MODEL_PATH = os.path.join(MODEL_DIR, "model.pkl")
ENCODER_PATH = os.path.join(MODEL_DIR, "label_encoder.pkl")
SCALER_PATH = os.path.join(MODEL_DIR, "scaler.pkl")
METRICS_JSON_PATH = os.path.join(MODEL_DIR, "metrics.json")
HAND_MODEL_PATH = "hand_landmarker.task"

# Umbral de confianza minimo para aceptar una prediccion
UMBRAL_CONFIANZA = 0.7

# Conexiones de la mano
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (0, 9), (9, 10), (10, 11), (11, 12),
    (0, 13), (13, 14), (14, 15), (15, 16),
    (0, 17), (17, 18), (18, 19), (19, 20),
    (5, 9), (9, 13), (13, 17),
]


def verificar_archivos():
    archivos = {
        "Modelo": MODEL_PATH,
        "Encoder": ENCODER_PATH,
        "Scaler": SCALER_PATH,
        "Hand Landmarker": HAND_MODEL_PATH,
    }
    falta = False
    for nombre, path in archivos.items():
        if not os.path.exists(path):
            print(f"[ERROR] Falta {nombre}: {path}")
            falta = True
    if falta:
        print("\nEjecuta primero:")
        print("  1. python collect_dataset.py  (generar dataset)")
        print("  2. python train_model.py      (entrenar modelo)")
        sys.exit(1)


def cargar_modelo():
    print("[...] Cargando modelo...")
    modelo = joblib.load(MODEL_PATH)
    encoder = joblib.load(ENCODER_PATH)
    scaler = joblib.load(SCALER_PATH)

    info_modelo = {}
    if os.path.exists(METRICS_JSON_PATH):
        with open(METRICS_JSON_PATH, "r") as f:
            info_modelo = json.load(f)

    nombre_modelo = info_modelo.get("mejor_modelo", "Desconocido")
    accuracy = info_modelo.get("mejor_accuracy", 0)
    clases = list(encoder.classes_)

    print(f"[OK] Modelo cargado: {nombre_modelo}")
    print(f"[OK] Accuracy: {accuracy:.4f}")
    print(f"[OK] Clases: {clases}")

    return modelo, encoder, scaler


def crear_detector():
    base_options = python.BaseOptions(model_asset_path=HAND_MODEL_PATH)
    options = vision.HandLandmarkerOptions(
        base_options=base_options,
        running_mode=vision.RunningMode.VIDEO,
        num_hands=1,
        min_hand_detection_confidence=0.7,
        min_tracking_confidence=0.5
    )
    return vision.HandLandmarker.create_from_options(options)


def extraer_landmarks_normalizados(hand_landmarks):
    x_vals = [lm.x for lm in hand_landmarks]
    y_vals = [lm.y for lm in hand_landmarks]
    min_x = min(x_vals)
    min_y = min(y_vals)

    landmarks = []
    for lm in hand_landmarks:
        landmarks.append(lm.x - min_x)
        landmarks.append(lm.y - min_y)
        landmarks.append(lm.z)
    return landmarks


def predecir(modelo, scaler, encoder, landmarks):
    """
    Realiza una prediccion con el modelo.
    Retorna: (etiqueta, confianza)
    """
    features = np.array(landmarks).reshape(1, -1)
    features_scaled = scaler.transform(features)

    # Prediccion
    prediccion = modelo.predict(features_scaled)[0]
    etiqueta = encoder.inverse_transform([prediccion])[0]

    # Confianza (probabilidad)
    if hasattr(modelo, "predict_proba"):
        probabilidades = modelo.predict_proba(features_scaled)[0]
        confianza = max(probabilidades)
    else:
        confianza = 1.0

    return etiqueta, confianza


def dibujar_landmarks(frame, hand_landmarks):
    """Dibuja los landmarks sobre el frame."""
    h, w, _ = frame.shape
    puntos = []
    for lm in hand_landmarks:
        px, py = int(lm.x * w), int(lm.y * h)
        puntos.append((px, py))
        cv2.circle(frame, (px, py), 5, (0, 255, 0), -1)
        cv2.circle(frame, (px, py), 7, (255, 255, 255), 1)
    for start, end in HAND_CONNECTIONS:
        if start < len(puntos) and end < len(puntos):
            cv2.line(frame, puntos[start], puntos[end], (255, 255, 255), 2)
    return frame


def main():
    verificar_archivos()
    modelo, encoder, scaler = cargar_modelo()

    print("[...] Iniciando detector de manos...")
    detector = crear_detector()

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[ERROR] No se pudo abrir la camara.")
        sys.exit(1)

    print("\n" + "=" * 55)
    print("  Prediccion en Tiempo Real")
    print("=" * 55)
    print("  ESPACIO   = Agregar palabra al mensaje")
    print("  BACKSPACE = Borrar ultima palabra")
    print("  R         = Resetear mensaje")
    print("  Q         = Salir")
    print("=" * 55)

    frame_timestamp = 0
    mensaje = []
    prediccion_actual = ""
    confianza_actual = 0.0
    ultima_prediccion = ""
    prediccion_estable_count = 0
    ESTABILIDAD_REQUERIDA = 10  # Frames consecutivos con misma prediccion

    # Metricas de rendimiento
    total_predicciones = 0
    predicciones_aceptadas = 0
    tiempo_inicio = time.time()

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.flip(frame, 1)
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # Detectar mano
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame_rgb)
        frame_timestamp += 33
        result = detector.detect_for_video(mp_image, frame_timestamp)

        hand_detected = False
        prediccion_frame = ""
        confianza_frame = 0.0

        if result.hand_landmarks and len(result.hand_landmarks) > 0:
            hand = result.hand_landmarks[0]
            hand_detected = True
            frame = dibujar_landmarks(frame, hand)

            # Extraer landmarks y predecir
            landmarks = extraer_landmarks_normalizados(hand)
            prediccion_frame, confianza_frame = predecir(modelo, scaler, encoder, landmarks)
            total_predicciones += 1

            # Filtro de estabilidad: solo acepta si la prediccion se mantiene
            if prediccion_frame == ultima_prediccion:
                prediccion_estable_count += 1
            else:
                prediccion_estable_count = 0
                ultima_prediccion = prediccion_frame

            # Solo mostrar prediccion estable con confianza suficiente
            if prediccion_estable_count >= ESTABILIDAD_REQUERIDA and confianza_frame >= UMBRAL_CONFIANZA:
                prediccion_actual = prediccion_frame
                confianza_actual = confianza_frame
                predicciones_aceptadas += 1
            elif confianza_frame < UMBRAL_CONFIANZA:
                prediccion_actual = f"({prediccion_frame}?)"
                confianza_actual = confianza_frame

        # ========================
        # INTERFAZ
        # ========================
        h, w, _ = frame.shape

        # Panel superior - Prediccion
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, 120), (0, 0, 0), -1)
        frame = cv2.addWeighted(overlay, 0.7, frame, 0.3, 0)

        if hand_detected and prediccion_actual:
            # Color segun confianza
            if confianza_actual >= UMBRAL_CONFIANZA:
                color_pred = (0, 255, 0)  # Verde
            elif confianza_actual >= 0.5:
                color_pred = (0, 255, 255)  # Amarillo
            else:
                color_pred = (0, 0, 255)  # Rojo

            cv2.putText(frame, f"Seña: {prediccion_actual}",
                        (10, 35), cv2.FONT_HERSHEY_SIMPLEX, 1.0, color_pred, 2)
            cv2.putText(frame, f"Confianza: {confianza_actual:.1%}",
                        (10, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color_pred, 1)

            # Barra de confianza
            bar_w = 200
            bar_x = 10
            bar_y = 80
            cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_w, bar_y + 15), (60, 60, 60), -1)
            fill = int(bar_w * confianza_actual)
            cv2.rectangle(frame, (bar_x, bar_y), (bar_x + fill, bar_y + 15), color_pred, -1)
            cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_w, bar_y + 15), (255, 255, 255), 1)

            # Linea del umbral
            umbral_x = bar_x + int(bar_w * UMBRAL_CONFIANZA)
            cv2.line(frame, (umbral_x, bar_y - 3), (umbral_x, bar_y + 18), (0, 0, 255), 2)

        else:
            cv2.putText(frame, "Muestra una seña con la mano",
                        (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (150, 150, 150), 1)

        # Panel inferior - Mensaje acumulado
        overlay2 = frame.copy()
        cv2.rectangle(overlay2, (0, h - 80), (w, h), (0, 0, 0), -1)
        frame = cv2.addWeighted(overlay2, 0.7, frame, 0.3, 0)

        mensaje_texto = " ".join(mensaje) if mensaje else "(mensaje vacio)"
        cv2.putText(frame, f"Mensaje: {mensaje_texto}",
                    (10, h - 50), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(frame, "ESPACIO=agregar | ENTER=enviar | BACKSPACE=borrar | R=reset | Q=salir",
                    (10, h - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (150, 150, 150), 1)

        # Indicador de mano
        if not hand_detected:
            cv2.putText(frame, "NO SE DETECTA MANO",
                        (10, h - 100), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

        cv2.imshow("Prediccion", frame)

        # ========================
        # CONTROLES
        # ========================
        key = cv2.waitKey(1) & 0xFF

        # ESPACIO = Agregar palabra al mensaje
        if key == 32:
            if prediccion_actual and confianza_actual >= UMBRAL_CONFIANZA:
                mensaje.append(prediccion_actual)
                print(f"  [+] Agregado: '{prediccion_actual}' -> Mensaje: {' '.join(mensaje)}")

        # BACKSPACE = Borrar ultima palabra
        elif key == 8:
            if mensaje:
                borrada = mensaje.pop()
                print(f"  [-] Borrado: '{borrada}' -> Mensaje: {' '.join(mensaje)}")

        # R = Resetear mensaje
        elif key == ord("r") or key == ord("R"):
            mensaje = []
            print(f"  [R] Mensaje reseteado")

        # Q = Salir
        elif key == ord("q") or key == ord("Q"):
            break

    # Cerrar
    cap.release()
    cv2.destroyAllWindows()

    # Metricas de sesion
    tiempo_total = time.time() - tiempo_inicio
    print(f"\n{'=' * 55}")
    print(f"  Metricas de Sesion")
    print(f"{'=' * 55}")
    print(f"  Tiempo total: {tiempo_total:.1f}s")
    print(f"  Predicciones totales: {total_predicciones}")
    print(f"  Predicciones aceptadas: {predicciones_aceptadas}")
    if total_predicciones > 0:
        print(f"  Tasa de aceptacion: {predicciones_aceptadas/total_predicciones:.1%}")
    print(f"{'=' * 55}")


if __name__ == "__main__":
    main()