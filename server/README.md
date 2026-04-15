# Server — API REST

Expone el modelo de ML y la integracion con Telegram via HTTP.

## Crear el entorno virtual

```bash
py -3.12 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Configurar variables de entorno

```bash
copy .env.example .env
```

Editar `.env`:

```env
MODEL_DIR=../ml/model
CONFIDENCE_THRESHOLD=0.8
TELEGRAM_BOT_TOKEN=        # token de @BotFather
TELEGRAM_CHAT_ID=          # ID del chat destino
HOST=0.0.0.0
PORT=8000
```

## Levantar

```bash
venv\Scripts\activate
python main.py
```

## Endpoints

| Metodo | Ruta | Descripcion |
|---|---|---|
| GET | `/api/health` | Estado del servidor |
| GET | `/api/model/info` | Metadata del modelo |
| GET | `/api/model/classes` | Clases disponibles |
| POST | `/api/model/predict` | Predecir seña desde landmarks |

Documentacion interactiva: `http://localhost:8000/docs`

> El modelo debe estar entrenado antes de levantar el servidor.
> Ejecuta primero `ml/training_final.py`.
