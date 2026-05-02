# HandTalk AI - Manual Tecnico

## Indice

1. [Descripcion General](#descripcion-general)
2. [Arquitectura del Sistema](#arquitectura-del-sistema)
3. [Requisitos Tecnicos](#requisitos-tecnicos)
4. [Instalacion y Configuracion](#instalacion-y-configuracion)
5. [Modulos del Sistema](#modulos-del-sistema)
   - [Modulo de Recoleccion de Dataset](#modulo-de-recoleccion-de-dataset)
   - [Modulo de Entrenamiento](#modulo-de-entrenamiento)
   - [Modulo de Inferencia y API](#modulo-de-inferencia-y-api)
   - [Modulo de Comunicacion (Telegram)](#modulo-de-comunicacion-telegram)
   - [Interfaz de Usuario](#interfaz-de-usuario)
6. [Flujo de Trabajo](#flujo-de-trabajo)
7. [Configuracion Avanzada](#configuracion-avanzada)
8. [Metricas y Logging](#metricas-y-logging)
9. [Resolucion de Problemas](#resolucion-de-problemas)
10. [Licencia](#licencia)

## Descripcion General

HandTalk AI es un sistema de reconocimiento de lenguaje de señas basado en landmarks de mano. El proyecto actual esta implementado en Python y se compone de tres bloques principales:

- Recoleccion de datos con camara usando MediaPipe.
- Entrenamiento de modelos de clasificacion con scikit-learn.
- Exposicion de inferencia mediante API REST con FastAPI.

### Objetivos Principales

- Capturar muestras de senas de forma estructurada para construir el dataset.
- Entrenar y comparar multiples algoritmos de clasificacion.
- Servir predicciones en tiempo real mediante endpoints HTTP.

## Arquitectura del Sistema

El proyecto utiliza una arquitectura modular en capas, organizada para separar las responsabilidades principales del sistema y facilitar su mantenimiento, pruebas y futuras mejoras. La solución se divide en módulos independientes que interactúan entre sí para capturar video en tiempo real, procesar la imagen, extraer características de la mano, realizar la predicción mediante un modelo de Machine Learning y mostrar el resultado al usuario.

### Diagrama de Componentes

![alt text](image.png)

## Flujo de Datos

1. El navegador accede a la cámara con `getUserMedia`
2. MediaPipe Tasks (JavaScript) detecta la mano en cada frame
3. Se extraen 21 landmarks (63 floats: x, y, z por punto)
4. Los landmarks se normalizan: `x_norm = x - min(x)`, `y_norm = y - min(y)`
5. Cada 1.5 segundos se envían al backend via `POST /api/model/predict`
6. El backend carga el modelo y retorna `label`, `confidence`, `accepted`
7. Si `confidence >= umbral` configurado, se muestra la predicción-
8. El usuario acumula señas con ESPACIO y envía a Telegram
   ![Descripción de la imagen](/docs/arquitecturasistema.png)

---

## Modelo de Machine Learning

### Algoritmo seleccionado: K-Nearest Neighbors (KNN)

El sistema evaluó cuatro algoritmos de clasificación y seleccionó automáticamente el de mejor desempeño. KNN fue elegido por obtener el mayor accuracy con el menor tiempo de entrenamiento.

### Comparativa de modelos evaluados

| Modelo              | Accuracy | F1-Score | Tiempo entrenamiento |
| ------------------- | -------- | -------- | -------------------- |
| **KNN**             | 99.96%   | 99.96%   | 0.01s                |
| SVM                 | 99.96%   | 99.96%   | 85.94s               |
| Random Forest       | 99.85%   | 99.85%   | 55.43s               |
| Logistic Regression | 99.85%   | 99.85%   | 8.00s                |

KNN y SVM obtuvieron exactamente el mismo accuracy y F1-Score, pero KNN fue seleccionado por su tiempo de entrenamiento significativamente menor (0.01s vs 85.94s).

### Features (características de entrada)

Cada muestra consiste en **63 valores numéricos** correspondientes a los 21 landmarks de la mano detectados por MediaPipe:

- 21 puntos × 3 coordenadas (x, y, z) = 63 features
- **x_norm** = x - min(x) — normalizado por posición horizontal
- **y_norm** = y - min(y) — normalizado por posición vertical
- **z** — profundidad relativa, sin modificar

Esta normalización hace el modelo invariante a la posición de la mano en la imagen.

### Técnicas de aumento de datos

El dataset fue enriquecido con dos técnicas:

- **Espejo (mirroring):** cada muestra se duplicó generando su reflejo horizontal, permitiendo reconocer señas con ambas manos
- **Aumentación de datos:** se generaron variaciones de cada muestra para mejorar la robustez del modelo

### Clases reconocidas (13 clases)

`A, B, C, HOLA, L, N, NO, SI, U, V, W, X, Y`

### Pipeline de predicción

```
landmarks raw (cámara)
    → normalización (restar min_x, min_y)
    → StandardScaler (scaler.pkl)
    → KNN.predict()
    → LabelEncoder.inverse_transform()
    → { label, confidence }
```

---

## Proceso de Entrenamiento

### Recolección del Dataset (`dataset/main.py`)

El dataset fue recolectado manualmente por el equipo usando la cámara web. El script `main.py` abre una ventana con la cámara en tiempo real y permite capturar muestras de cada seña de forma interactiva.

**Proceso de captura:**

1. Se selecciona la seña con las teclas numéricas (1-13)
2. El operador posiciona la mano frente a la cámara
3. Se presiona `S` para iniciar la captura automática
4. MediaPipe detecta la mano y extrae los 21 landmarks por frame
5. Se capturan **1,000 muestras por clase** automáticamente
6. El script pausa al completar cada clase y guarda en CSV

**Parámetros de detección durante captura:**

- Confianza mínima de detección: 90%
- Confianza mínima de tracking: 70%
- Solo 1 mano por frame

### Formato del Dataset

Los datos se guardan en `dataset/data.csv` con el siguiente formato:

```
label, x0, y0, z0, x1, y1, z1, ..., x20, y20, z20
A, 0.0, 0.0, -0.08, 0.12, 0.03, ...
```

Cada fila representa una muestra con 64 columnas — 1 etiqueta + 63 features (21 landmarks × 3 coordenadas).

### Normalización de landmarks

Antes de guardar cada muestra, los landmarks se normalizan para que el modelo sea invariante a la posición de la mano en la imagen:

```python
x_norm = lm.x - min(x_vals)
y_norm = lm.y - min(y_vals)
z = lm.z  # sin modificar
```

### Aumento de datos

El dataset fue enriquecido con dos técnicas aplicadas durante el entrenamiento:

- **Espejo (mirroring):** cada muestra se duplica generando su reflejo horizontal, permitiendo reconocer señas independientemente de la mano usada
- **Aumentación:** se generaron variaciones adicionales por muestra para mejorar robustez

### Entrenamiento y selección del modelo

Se evaluaron 4 algoritmos con validación cruzada:

```
Dataset → Train/Test split → Entrenamiento × 4 algoritmos
       → Comparar accuracy y F1 → Seleccionar mejor modelo
       → Guardar model.pkl + scaler.pkl + label_encoder.pkl + metrics.json
```

El modelo ganador (**KNN**) y todos los artefactos se guardan en `dataset/model_test/`.

### Scripts utilizados

| Script      | Función                                             |
| ----------- | --------------------------------------------------- |
| `main.py`   | Recolección interactiva del dataset con cámara      |
| `parche.py` | Corrige bug de MediaPipe en Windows con Python 3.11 |

> **Nota:** El script de entrenamiento está integrado en el flujo del proyecto. Los artefactos entrenados (`model_test/`) se copian al servidor para ser usados en producción.

---

### Tecnologías principales

| Tecnología           | Uso                                              |
| -------------------- | ------------------------------------------------ |
| Python 3.11          | Lenguaje principal del backend                   |
| FastAPI              | Framework del servidor REST                      |
| scikit-learn         | Entrenamiento y evaluación del modelo ML         |
| MediaPipe (Python)   | Detección de manos para recolección de dataset   |
| MediaPipe Tasks (JS) | Detección de manos en tiempo real en el frontend |
| React + Vite         | Interfaz de usuario                              |
| Docker               | Contenerización del backend                      |
| Telegram Bot API     | Envío de mensajes                                |

## Requisitos Tecnicos

### Hardware

- Camara web compatible con OpenCV.
- Equipo con capacidad para entrenamiento local (CPU multi-core recomendado).

### Software

- Python recomendado: 3.12.
- Docker opcional para levantar la API (imagen base actual del Dockerfile: Python 3.10-slim).

### Dependencias Principales

- Vision: opencv-python, mediapipe.
- ML: scikit-learn, numpy, scipy, joblib, matplotlib.
- API: fastapi, uvicorn, httpx, python-dotenv.

## Instalacion y Configuracion

### Preparacion Inicial

Clonar el repositorio y posicionarse en la raiz del proyecto.

```powershell
git clone <URL_DEL_REPOSITORIO>
cd IA1_1S2026_G04_Proyecto2
```

### Instalacion por Modulo

Cada modulo se ejecuta con su propio entorno virtual.

```powershell
# Dataset
cd dataset
py -3.12 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

# ML
cd ..\ml
py -3.12 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

# Server
cd ..\server
py -3.12 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### Configuracion de Variables de Entorno (Server)

```powershell
cd server
copy .env.example .env
```

Variables disponibles:

| Variable             | Descripcion                       | Valor por defecto |
| -------------------- | --------------------------------- | ----------------- |
| MODEL_DIR            | Ruta de los artefactos del modelo | ../ml/model       |
| CONFIDENCE_THRESHOLD | Umbral minimo para accepted=true  | 0.8               |
| TELEGRAM_BOT_TOKEN   | Token del bot de Telegram         | vacio             |
| TELEGRAM_CHAT_ID     | Chat ID destino                   | vacio             |
| HOST                 | Host de FastAPI                   | 0.0.0.0           |
| PORT                 | Puerto de FastAPI                 | 8000              |

## Modulos del Sistema

### Modulo de Recoleccion de Dataset

Responsable de capturar muestras desde camara y guardarlas en dataset/dataset/data.csv.

Funciones clave:

- Deteccion de mano con MediaPipe Tasks.
- Extraccion de 63 features por muestra (21 x 3).
- Control de captura por teclado.
- Guardado opcional de imagenes de evidencia.

Controles:

- 1-13: seleccionar sena.
- S: iniciar/pausar captura.
- N: pasar a la siguiente sena.
- Q: salir.

### Modulo de Entrenamiento

Entrena y evalua cuatro algoritmos: KNN, SVM, Random Forest y Logistic Regression.

Pipeline principal de ml/training.py:

1. Carga de CSV.
2. Split train/test estratificado (80/20).
3. Espejo horizontal de landmarks en train.
4. Escalado con StandardScaler.
5. Augmentation (ruido, escala, rotacion, traslacion).
6. Cross-validation.
7. Evaluacion en test y seleccion del mejor modelo.
8. Exportacion de artefactos y metricas.

### Modulo de Inferencia y API

El servidor FastAPI expone el modelo entrenado para consumo externo.

Endpoints actuales:

- GET /api/health
- GET /api/model/info
- GET /api/model/classes
- POST /api/model/predict

### Modulo de Comunicacion (Telegram)

Existe un servicio implementado en server/telegram_service.py para enviar mensajes por Bot API.

### Interfaz de Usuario

El proyecto tiene dos interfaces operativas actuales:

- Interfaz visual de OpenCV para captura de dataset.
- Interfaz de documentacion interactiva (Swagger UI) para la API.

## Flujo de Trabajo

1. Recolectar datos:

```powershell
cd dataset
venv\Scripts\activate
python main.py
```

2. Entrenar modelo:

```powershell
cd ml
venv\Scripts\activate
python training.py
```

3. Levantar servidor:

```powershell
cd server
venv\Scripts\activate
copy .env.example .env
python main.py
```

4. Consumir API desde /docs o desde cliente externo.

## Configuracion Avanzada

### Parametros de entrenamiento

En ml/training.py se pueden ajustar:

- TEST_SIZE
- CV_FOLDS
- AUG_COPIES
- AUG_NOISE_STD
- AUG_SCALE_RANGE
- AUG_ROTATION_DEG
- AUG_TRANS_RANGE

### Umbral de aceptacion en API

CONFIDENCE_THRESHOLD define el valor minimo de confianza para accepted=true en la respuesta de prediccion.

### Ejecucion con Docker Compose

```powershell
docker compose up --build
```

Configuracion actual:

- Servicio: api
- Puerto: 8000:8000
- Volumen: ./server -> /app

## Metricas y Logging

### Metricas generadas en entrenamiento

En ml/model se generan:

- metrics.json
- metrics.txt
- confusion_matrix.png
- confusion_matrix_2nd.png

Las metricas principales evaluadas incluyen accuracy, precision, recall y f1_score.

### Metricas en inferencia local

ml/model.py muestra metricas de sesion (predicciones totales, aceptadas y tasa de aceptacion) al finalizar la ejecucion.

## Resolucion de Problemas

### El servidor indica modelo no disponible

- Verificar existencia de model.pkl, scaler.pkl y label_encoder.pkl en ml/model.
- Reentrenar con python training.py.

### Error con hand_landmarker.task

- Confirmar que el archivo existe en dataset/ para captura y en ml/ para inferencia local.
- Descargar nuevamente desde el enlace oficial de MediaPipe si es necesario.

### Predicciones inestables

- Incrementar cantidad y variedad de muestras por clase.
- Mejorar iluminacion y encuadre de la mano durante captura.
- Ajustar CONFIDENCE_THRESHOLD segun el comportamiento observado.

## Licencia

Este proyecto se distribuye bajo la licencia indicada en el archivo LICENSE en la raiz del repositorio.
