"""
=============================================================
  HandTalk AI - Script de Recoleccion de Dataset
  (Compatible con MediaPipe 0.10.30+ / tasks API)
=============================================================

ANTES DE USAR - Descargar el modelo:
  PowerShell:
  Invoke-WebRequest -Uri "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task" -OutFile "hand_landmarker.task"

  Linux/WSL:
  wget https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task

COMO USAR:
1. pip install opencv-python mediapipe
2. Descargar hand_landmarker.task (ver arriba)
3. python main.py
4. La camara se abre y se queda abierta
5. Presiona las teclas numericas para elegir sena
6. Presiona 'S' para iniciar captura
7. Presiona 'N' para pasar a la siguiente sena
8. Presiona 'Q' para salir
=============================================================
"""

import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import csv
import os
import sys
import time

# ========================
# CONFIGURACION
# ========================
DATA_DIR = "dataset"
CSV_FILE = os.path.join(DATA_DIR, "data.csv")
IMAGES_DIR = os.path.join(DATA_DIR, "images")
MODEL_PATH = "hand_landmarker.task"
MUESTRAS_POR_SENA = 1000
GUARDAR_IMAGENES = True
CAP_WIDTH  = 9999
CAP_HEIGHT = 9999

# ========================
# SENAS DISPONIBLES (con tecla de acceso rapido)
# ========================
SENAS = [
    ("1", "A",    "Puno cerrado, pulgar al lado (ASL)"),
    ("2", "B",    "Mano abierta, dedos juntos, pulgar cruzado (ASL)"),
    ("3", "C",    "Mano en forma de C (ASL)"),
    ("4", "L",    "Pulgar e indice extendidos en L (ASL)"),
    ("5", "N",    "Puno cerrado, pulgar entre medio de indice y medio (ASL)"),
    ("6","U",    "Dos dedos extendidos juntos (ASL)"),
    ("7", "V",    "Indice y medio en V / paz (ASL)"),
    ("8", "W",    "Tres dedos extendidos (ASL)"),
    ("9", "X",    "Indice doblado, pulgar cruzado (ASL)"),
    ("10", "Y",    "Pulgar y menique extendidos / hang loose (ASL)"),
    ("11", "NO",   "Puno cerrado al frente"),
    ("12", "HOLA", "Mano completamente abierta, dedos separados"),
    ("13", "SI",   "Pulgar arriba (like)"),
]

TECLA_MAP = {s[0]: i for i, s in enumerate(SENAS)}

# ========================
# CONEXIONES DE LA MANO
# ========================
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (0, 9), (9, 10), (10, 11), (11, 12),
    (0, 13), (13, 14), (14, 15), (15, 16),
    (0, 17), (17, 18), (18, 19), (19, 20),
    (5, 9), (9, 13), (13, 17),
]


def verificar_modelo():
    if not os.path.exists(MODEL_PATH):
        print(f"\n[ERROR] No se encontro el modelo: {MODEL_PATH}")
        print(f"\nDescargalo con:")
        print(f'  Invoke-WebRequest -Uri "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task" -OutFile "hand_landmarker.task"')
        sys.exit(1)


def crear_detector():
    base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
    options = vision.HandLandmarkerOptions(
        base_options=base_options,
        running_mode=vision.RunningMode.VIDEO,
        num_hands=1,
        min_hand_detection_confidence=0.9,
        min_tracking_confidence=0.7
    )
    return vision.HandLandmarker.create_from_options(options)


def crear_directorios():
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(IMAGES_DIR, exist_ok=True)
    for _, label, _ in SENAS:
        os.makedirs(os.path.join(IMAGES_DIR, label), exist_ok=True)


def crear_csv_si_no_existe():
    if not os.path.exists(CSV_FILE):
        headers = ["label"]
        for i in range(21):
            headers.extend([f"x{i}", f"y{i}", f"z{i}"])
        with open(CSV_FILE, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
        print(f"[OK] Archivo CSV creado: {CSV_FILE}")


def contar_muestras_todas():
    """Cuenta muestras para todas las señas de una vez."""
    conteos = {label: 0 for _, label, _ in SENAS}
    if not os.path.exists(CSV_FILE):
        return conteos
    with open(CSV_FILE, "r") as f:
        reader = csv.reader(f)
        next(reader, None)
        for row in reader:
            if row and row[0] in conteos:
                conteos[row[0]] += 1
    return conteos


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


def dibujar_landmarks(frame, hand_landmarks):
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


def dibujar_panel_lateral(frame, sena_actual_idx, conteos, capturing):
    """Dibuja un panel con la lista de señas y su progreso."""
    h, w, _ = frame.shape
    panel_w = 350
    # Fondo del panel
    overlay = frame.copy()
    cv2.rectangle(overlay, (w - panel_w, 0), (w, h), (30, 30, 30), -1)
    frame = cv2.addWeighted(overlay, 0.85, frame, 0.15, 0)

    x_start = w - panel_w + 10
    y = 30

    cv2.putText(frame, "SENAS (presiona 1-9, 0):", (x_start, y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
    y += 30

    for i, (tecla, label, desc) in enumerate(SENAS):
        count = conteos.get(label, 0)
        completa = count >= MUESTRAS_POR_SENA

        # Resaltar la sena seleccionada
        if i == sena_actual_idx:
            cv2.rectangle(frame, (x_start - 5, y - 15), (w - 10, y + 20), (50, 50, 100), -1)

        # Color segun estado
        if completa:
            color = (0, 200, 0)  # Verde
            estado = "OK"
        elif i == sena_actual_idx:
            color = (0, 255, 255)  # Amarillo
            estado = f"{count}/{MUESTRAS_POR_SENA}"
        else:
            color = (180, 180, 180)  # Gris
            estado = f"{count}/{MUESTRAS_POR_SENA}"

        texto = f"[{tecla}] {label}: {estado}"
        cv2.putText(frame, texto, (x_start, y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

        # Barra de progreso mini
        bar_x = x_start
        bar_y = y + 5
        bar_w = panel_w - 30
        progress = min(count / MUESTRAS_POR_SENA, 1.0)
        cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_w, bar_y + 4), (60, 60, 60), -1)
        cv2.rectangle(frame, (bar_x, bar_y), (bar_x + int(bar_w * progress), bar_y + 4),
                      (0, 200, 0) if completa else (0, 165, 255), -1)

        y += 40

    # Instrucciones
    y += 10
    cv2.putText(frame, "S = Iniciar/Pausar captura", (x_start, y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 200, 200), 1)
    y += 22
    cv2.putText(frame, "N = Siguiente seña", (x_start, y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 200, 200), 1)
    y += 22
    cv2.putText(frame, "Q = Salir y guardar", (x_start, y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 200, 200), 1)

    if capturing:
        y += 30
        cv2.putText(frame, ">> CAPTURANDO <<", (x_start, y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

    return frame


def main():
    verificar_modelo()
    crear_directorios()
    crear_csv_si_no_existe()

    print("\n[...] Cargando modelo de deteccion de manos...")
    detector = crear_detector()
    print("[OK] Modelo cargado.\n")

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[ERROR] No se pudo abrir la camara.")
        sys.exit(1)

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAP_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAP_HEIGHT)

    print("=" * 55)
    print("  Recoleccion de Dataset")
    print("=" * 55)
    print("  Camara abierta. Controles en la ventana.")
    print("  Presiona teclas 1-9, 0 para seleccionar sena.")
    print("  'S' para capturar, 'N' siguiente, 'Q' salir.")
    print("=" * 55)

    sena_actual_idx = 0
    capturing = False
    frame_timestamp = 0
    conteos = contar_muestras_todas()
    img_counters = {label: 0 for _, label, _ in SENAS}

    # Abrir CSV en modo append
    csv_file = open(CSV_FILE, "a", newline="")
    csv_writer = csv.writer(csv_file)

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
        _, label_actual, desc_actual = SENAS[sena_actual_idx]

        if result.hand_landmarks and len(result.hand_landmarks) > 0:
            hand = result.hand_landmarks[0]
            hand_detected = True
            frame = dibujar_landmarks(frame, hand)

            if capturing and conteos[label_actual] < MUESTRAS_POR_SENA:
                landmarks = extraer_landmarks_normalizados(hand)
                csv_writer.writerow([label_actual] + landmarks)
                conteos[label_actual] += 1

                # Guardar imagen de evidencia cada 50 muestras
                if GUARDAR_IMAGENES and conteos[label_actual] % 50 == 0:
                    img_counters[label_actual] += 1
                    img_path = os.path.join(IMAGES_DIR, label_actual,
                                            f"{label_actual}_{conteos[label_actual]}.jpg")
                    cv2.imwrite(img_path, frame)

                # Auto-pausar cuando se completa
                if conteos[label_actual] >= MUESTRAS_POR_SENA:
                    capturing = False
                    print(f"  [OK] '{label_actual}' completada! ({MUESTRAS_POR_SENA} muestras)")
                    csv_file.flush()

        # ========================
        # DIBUJAR INTERFAZ
        # ========================
        # Barra superior
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (frame.shape[1], 70), (0, 0, 0), -1)
        frame = cv2.addWeighted(overlay, 0.6, frame, 0.4, 0)

        # Sena actual
        cv2.putText(frame, f"Sena actual: {label_actual} - {desc_actual}",
                    (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

        # Estado de captura
        count = conteos[label_actual]
        if capturing:
            cv2.putText(frame, f"CAPTURANDO: {count}/{MUESTRAS_POR_SENA}",
                        (10, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        else:
            cv2.putText(frame, f"PAUSADO: {count}/{MUESTRAS_POR_SENA} | Presiona 'S' para capturar",
                        (10, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 165, 255), 1)

        # Indicador de mano
        if hand_detected:
            cv2.putText(frame, "MANO DETECTADA",
                        (10, frame.shape[0] - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        else:
            cv2.putText(frame, "NO SE DETECTA MANO",
                        (10, frame.shape[0] - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

        # Panel lateral
        frame = dibujar_panel_lateral(frame, sena_actual_idx, conteos, capturing)

        cv2.imshow("HandTalk AI - Dataset", frame)

        # ========================
        # CONTROLES
        # ========================
        key = cv2.waitKey(1) & 0xFF
        key_char = chr(key) if key < 128 else ""

        # Teclas numericas para seleccionar sena
        if key_char in TECLA_MAP:
            sena_actual_idx = TECLA_MAP[key_char]
            capturing = False
            _, label_nuevo, _ = SENAS[sena_actual_idx]
            print(f"  [->] Sena seleccionada: {label_nuevo}")

        # S = Iniciar/Pausar captura
        elif key_char.lower() == "s":
            if hand_detected:
                capturing = not capturing
                if capturing:
                    print(f"  [>] Captura iniciada para '{label_actual}'")
                else:
                    print(f"  [||] Captura pausada para '{label_actual}' ({conteos[label_actual]} muestras)")
                    csv_file.flush()
            else:
                print(f"  [!] No se detecta mano. Posiciona tu mano primero.")

        # N = Siguiente sena
        elif key_char.lower() == "n":
            capturing = False
            csv_file.flush()
            sena_actual_idx = (sena_actual_idx + 1) % len(SENAS)
            _, label_nuevo, _ = SENAS[sena_actual_idx]
            print(f"  [->] Siguiente sena: {label_nuevo}")

        # Q = Salir
        elif key_char.lower() == "q":
            break

    # Cerrar todo
    csv_file.close()
    cap.release()
    cv2.destroyAllWindows()

    # Resumen final
    print("\n" + "=" * 55)
    print("  Resumen del Dataset")
    print("=" * 55)
    total = 0
    completas = 0
    for _, label, _ in SENAS:
        count = conteos[label]
        total += count
        if count >= MUESTRAS_POR_SENA:
            completas += 1
        estado = "OK" if count >= MUESTRAS_POR_SENA else "  "
        print(f"  {estado} {label:6s}: {count:4d} muestras")
    print(f"\n  Total: {total} muestras")
    print(f"  Completas: {completas}/{len(SENAS)}")
    print(f"  Archivo: {CSV_FILE}")
    print("=" * 55)


if __name__ == "__main__":
    main()