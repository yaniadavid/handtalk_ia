# Manual Técnico — HandTalk AI
**Universidad San Carlos de Guatemala**  
**Facultad de Ingeniería — Ingeniería en Ciencias y Sistemas**  
**Inteligencia Artificial 1 — Grupo 4 — 1S2026**

---

## Índice

1. [Descripción General](#1-descripción-general)
2. [Arquitectura del Sistema](#2-arquitectura-del-sistema)
3. [Estructura del Repositorio](#3-estructura-del-repositorio)
4. [Módulo Dataset](#4-módulo-dataset)
5. [Módulo Server](#5-módulo-server)
6. [Módulo Frontend](#6-módulo-frontend)
7. [Integración con Telegram](#7-integración-con-telegram)
8. [Contenerización con Docker](#8-contenerización-con-docker)
9. [Instalación y Ejecución](#9-instalación-y-ejecución)
10. [Decisiones Técnicas y Limitaciones](#10-decisiones-técnicas-y-limitaciones)
11. [Trabajo Futuro](#11-trabajo-futuro)

---

## 1. Descripción General

HandTalk AI es un sistema inteligente de reconocimiento de señas manuales en tiempo real. El sistema captura video desde la cámara del usuario, detecta la mano mediante visión por computadora, extrae características relevantes (landmarks) y las clasifica usando un modelo de Machine Learning entrenado por el equipo. La seña reconocida se muestra en una interfaz web y puede enviarse a través de un bot de Telegram.

### Tecnologías principales

| Tecnología | Uso |
|---|---|
| Python 3.11 | Lenguaje principal del backend |
| FastAPI | Framework del servidor REST |
| scikit-learn | Entrenamiento y evaluación del modelo ML |
| MediaPipe (Python) | Detección de manos para recolección de dataset |
| MediaPipe Tasks (JS) | Detección de manos en tiempo real en el frontend |
| React + Vite | Interfaz de usuario |
| Docker | Contenerización del backend |
| Telegram Bot API | Envío de mensajes |

---

## 2. Arquitectura del Sistema
![Descripción de la imagen](/docs/arquitecturasistema.png)
### Flujo de predicción

1. El navegador accede a la cámara con `getUserMedia`
2. MediaPipe Tasks (JavaScript) detecta la mano en cada frame
3. Se extraen 21 landmarks (63 floats: x, y, z por punto)
4. Los landmarks se normalizan: `x_norm = x - min(x)`, `y_norm = y - min(y)`
5. Cada 1.5 segundos se envían al backend via `POST /api/model/predict`
6. El backend carga el modelo y retorna `label`, `confidence`, `accepted`
7. Si `confidence >= umbral` configurado, se muestra la predicción-
8. El usuario acumula señas con ESPACIO y envía a Telegram

---

## 3. Estructura del Repositorio

```
IA1_1S2026_G04_Proyecto2/
│
├── dataset/                    # Recolección de datos y entrenamiento
│   ├── main.py                 # Script de inferencia local con cámara
│   ├── collect_dataset.py      # Recolección de muestras del dataset
│   ├── train_model.py          # Entrenamiento y evaluación del modelo
│   ├── patch_mediapipe.py      # Parche para MediaPipe en Windows/Python 3.11
│   ├── hand_landmarker.task    # Modelo de detección de manos (MediaPipe)
│   ├── requirements.txt        # Dependencias del módulo dataset
│   ├── model/                  # Modelo entrenado
│   │   ├── model.pkl           # Modelo ML serializado
│   │   ├── label_encoder.pkl   # Encoder de etiquetas
│   │   ├── scaler.pkl          # Normalizador de features
│   │   └── metrics.json        # Métricas de evaluación
│   └── data/                   # Dataset recolectado (CSV por clase)
│
├── server/                     # Backend API
│   ├── main.py                 # Servidor FastAPI con todos los endpoints
│   ├── predictor.py            # Carga y uso del modelo ML
│   ├── telegram_service.py     # Integración con bot de Telegram
│   ├── config.py               # Configuración (host, puerto, rutas)
│   ├── Dockerfile              # Imagen Docker del backend
│   ├── requirements.txt        # Dependencias del backend
│   └── README.md               # Instrucciones del servidor
│
├── handtalk/                   # Frontend React
│   ├── src/
│   │   ├── App.jsx             # Componente principal y lógica central
│   │   ├── components/
│   │   │   ├── CameraPreview.jsx   # Cámara + detección MediaPipe
│   │   │   ├── PredictionCard.jsx  # Muestra predicción actual
│   │   │   ├── TelegramPanel.jsx   # Acumulación y envío de mensajes
│   │   │   ├── AdminPanel.jsx      # Configuración del sistema
│   │   │   ├── SignsList.jsx       # Lista de señas disponibles
│   │   │   ├── MessageHistory.jsx  # Historial de mensajes enviados
│   │   │   ├── Header.jsx          # Encabezado de la aplicación
│   │   │   └── StatusBadge.jsx     # Indicador de estado
│   │   └── services/
│   │       └── api.js          # Comunicación con el backend
│   ├── .env                    # Variables de entorno (VITE_TELEGRAM_CHAT_ID)
│   ├── package.json
│   └── vite.config.js
│
└── docker-compose.yml          # Orquestación de contenedores
```

---

## 4. Módulo Dataset

### Recolección de datos (`collect_dataset.py`)

El dataset fue creado por el equipo usando la cámara web. Para cada clase (seña) se capturaron múltiples muestras bajo diferentes condiciones de iluminación y posiciones. Cada muestra consiste en 63 floats — los 21 landmarks de la mano detectados por MediaPipe, con coordenadas x, y, z normalizadas.

### Clases entrenadas

El modelo reconoce las siguientes señas:
`A, B, C, HOLA, N, NO, SI, U, V, W, X, Y, Z`

### Entrenamiento (`train_model.py`)

Se evaluaron múltiples algoritmos de clasificación:

- K-Nearest Neighbors (KNN)
- Support Vector Machine (SVM)
- Random Forest
- Logistic Regression

El mejor modelo fue seleccionado automáticamente según accuracy en el conjunto de prueba. Los artefactos generados son:

| Archivo | Descripción |
|---|---|
| `model.pkl` | Modelo ML serializado con joblib |
| `label_encoder.pkl` | Transforma etiquetas string a numéricas |
| `scaler.pkl` | Normaliza los features de entrada |
| `metrics.json` | Accuracy, F1, matriz de confusión |

### Normalización de landmarks

Antes de predecir, los landmarks se normalizan para que el modelo sea invariante a la posición de la mano en la imagen:

```python
x_norm = lm.x - min(x_vals)
y_norm = lm.y - min(y_vals)
z = lm.z  # sin modificar
```

### Parche de MediaPipe en Windows (`patch_mediapipe.py`)

MediaPipe presenta un bug conocido en Windows con Python 3.11 (`AttributeError: function 'free' not found`). El script `patch_mediapipe.py` corrige este problema modificando el archivo de bindings de MediaPipe. Debe ejecutarse una sola vez después de instalar las dependencias.

---

## 5. Módulo Server

### Endpoints disponibles

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/health` | Estado del servidor y modelo |
| GET | `/api/model/info` | Metadata del modelo (accuracy, clases) |
| GET | `/api/model/classes` | Lista de señas disponibles |
| POST | `/api/model/predict` | Predice seña desde landmarks |
| POST | `/api/telegram/send` | Envía mensaje a Telegram |
| GET | `/api/telegram/test` | Verifica configuración del bot |

### Esquema de predicción

**Request:**
```json
{
  "landmarks": [0.0, 0.1, -0.002, ...]  // 63 floats
}
```

**Response:**
```json
{
  "label": "HOLA",
  "confidence": 0.97,
  "accepted": true,
  "all_probs": {
    "HOLA": 0.97,
    "SI": 0.02,
    "NO": 0.01
  }
}
```

### Configuración (`.env` del server)

```env
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
```

---

## 6. Módulo Frontend

### Componentes principales

**`CameraPreview.jsx`**
- Accede a la cámara con `getUserMedia`
- Carga MediaPipe Tasks (WebAssembly) desde CDN
- Ejecuta detección de manos en cada frame con `detectForVideo`
- Normaliza landmarks antes de enviarlos a `App.jsx`
- Incluye reconexión automática si el video se suspende

**`App.jsx`**
- Estado central de la aplicación
- Almacena landmarks en un `useRef` para evitar re-renders
- Llama al backend cada 1.5 segundos con `setInterval`
- Filtra predicciones según umbral de confianza configurado
- Gestiona historial de mensajes en `localStorage`

**`TelegramPanel.jsx`**
- Acumula señas en un `textarea` editable
- ESPACIO agrega la seña actual al mensaje
- BACKSPACE borra la última palabra
- El usuario puede editar el texto manualmente
- Envía el mensaje acumulado al backend

**`AdminPanel.jsx`**
- Ajuste del umbral de confianza (0-100%)
- Activar/desactivar envío a Telegram
- Configurar formato del mensaje

### Variables de entorno del frontend (`.env`)

```env
VITE_TELEGRAM_CHAT_ID=your_chat_id
```

---

## 7. Integración con Telegram

El sistema utiliza un bot de Telegram para enviar los mensajes reconocidos. La comunicación se realiza a través del backend para proteger el token del bot.

### Configuración del bot

1. Crear un bot con [@BotFather](https://t.me/BotFather) en Telegram
2. Obtener el `BOT_TOKEN`
3. Obtener el `CHAT_ID` del grupo o chat destino
4. Configurar las variables en el `.env` del server

### Flujo de envío

```
Usuario presiona "Enviar a Telegram"
    → Frontend hace POST /api/telegram/send
    → Backend llama a Telegram Bot API
    → Mensaje llega al chat configurado
    → Frontend actualiza historial local
```

---

## 8. Contenerización con Docker

El backend está contenerizado con Docker para garantizar reproducibilidad.

### `Dockerfile` (server)

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### `docker-compose.yml`

```yaml
version: "3.8"
services:
  server:
    build: ./server
    ports:
      - "8000:8000"
    env_file:
      - ./server/.env
```

### Comandos

```bash
# Construir y levantar
docker-compose up --build

# Solo levantar
docker-compose up

# Detener
docker-compose down
```

---

## 9. Instalación y Ejecución

### Requisitos previos

- Python 3.11
- Node.js 18+
- pnpm
- Docker (opcional)

### Backend

```bash
cd server
py -3.11 -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Dataset / Entrenamiento

```bash
cd dataset
py -3.11 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python patch_mediapipe.py    # Solo la primera vez en Windows
python collect_dataset.py    # Recolectar muestras
python train_model.py        # Entrenar modelo
```

### Frontend

```bash
cd handtalk
pnpm install
pnpm dev
```

Abrir **http://localhost:5173**

---

## 10. Decisiones Técnicas y Limitaciones

### Decisiones tomadas

**MediaPipe en el frontend (JavaScript)**
Se decidió correr MediaPipe directamente en el navegador usando WebAssembly. Esto evita enviar imágenes al servidor (más eficiente en red) y permite predicciones en tiempo real sin latencia de transmisión de video.

**Landmarks normalizados**
La normalización de landmarks (restar el mínimo de x e y) hace que el modelo sea invariante a la posición de la mano en la pantalla. Sin esta normalización el modelo predice incorrectamente.

**Intervalo de predicción de 1.5 segundos**
Se eligió este intervalo para balancear fluidez de la interfaz con carga al servidor. Un intervalo menor generaba demasiadas peticiones.

**Historial en localStorage**
El historial de mensajes se persiste en el navegador usando localStorage para evitar dependencia de una base de datos, manteniendo el sistema simple y fácil de desplegar.

### Limitaciones conocidas

- El modelo fue entrenado con dataset propio de tamaño limitado, lo que puede afectar la precisión en condiciones de iluminación muy diferentes a las de entrenamiento.
- Algunas señas similares geométricamente (NO, C, O) pueden confundirse entre sí.
- El sistema funciona con una sola mano — señas que requieran dos manos no están soportadas.
- El parche de MediaPipe para Windows es necesario en Python 3.11 y debe ejecutarse manualmente.

---

## 11. Trabajo Futuro

- Reentrenar el modelo con más muestras por clase y mayor variedad de usuarios e iluminaciones
- Agregar soporte para dos manos para ampliar el vocabulario de señas
- Implementar detección de señas adicionales mediante reglas geométricas para letras con posiciones únicas
- Agregar autenticación al panel administrativo
- Implementar base de datos para historial persistente entre sesiones
- Soporte para múltiples idiomas de señas (ASL, LSE, LSG)

---

*Manual Técnico — HandTalk AI — Grupo 4 — IA1 1S2026*
