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

La arquitectura del proyecto es modular y separa claramente la captura de datos, el entrenamiento y el servicio de inferencia.

### Diagrama de Componentes

```text
┌───────────────────────────────────────────────────┐
│                   HandTalk AI                    │
└───────────────┬───────────────────┬───────────────┘
                │                   │
      ┌─────────▼─────────┐   ┌─────▼─────────────────┐
      │ Modulo Dataset    │   │ Modulo ML             │
      │ (dataset/main.py) │   │ (ml/training.py)      │
      │                   │   │                       │
      │ - Captura camara  │   │ - Split train/test    │
      │ - Landmarks (63)  │   │ - Escalado            │
      │ - CSV + imagenes  │   │ - Augmentation        │
      └─────────┬─────────┘   │ - Entrena 4 modelos   │
                │             │ - Exporta artefactos  │
                │             └─────┬─────────────────┘
                │                   │
                └──────────────┬────┘
                               │
                      ┌────────▼─────────┐
                      │ Modulo Server    │
                      │ (server/main.py) │
                      │                  │
                      │ - Carga modelo   │
                      │ - API REST       │
                      │ - Swagger /docs  │
                      └──────────────────┘
```

### Flujo de Datos

1. El modulo de dataset detecta la mano y extrae 21 landmarks.
2. Cada muestra se transforma en 63 valores [x, y, z] normalizados y se guarda en CSV.
3. El modulo de entrenamiento consume el CSV, entrena modelos y guarda artefactos en ml/model.
4. El servidor carga los artefactos y responde predicciones via /api/model/predict.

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

| Variable | Descripcion | Valor por defecto |
|---|---|---|
| MODEL_DIR | Ruta de los artefactos del modelo | ../ml/model |
| CONFIDENCE_THRESHOLD | Umbral minimo para accepted=true | 0.8 |
| TELEGRAM_BOT_TOKEN | Token del bot de Telegram | vacio |
| TELEGRAM_CHAT_ID | Chat ID destino | vacio |
| HOST | Host de FastAPI | 0.0.0.0 |
| PORT | Puerto de FastAPI | 8000 |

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

Swagger:

- http://localhost:8000/docs

### Modulo de Comunicacion (Telegram)

Existe un servicio implementado en server/telegram_service.py para enviar mensajes por Bot API.

Estado actual:

- El servicio esta disponible a nivel de codigo.
- No hay endpoint publico en server/main.py que lo exponga directamente.

### Interfaz de Usuario

El proyecto tiene dos interfaces operativas actuales:

- Interfaz visual de OpenCV para captura de dataset.
- Interfaz de documentacion interactiva (Swagger UI) para la API.

Nota: la carpeta client existe, pero por ahora no contiene una interfaz web implementada.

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

