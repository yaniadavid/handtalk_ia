# IA1_1S2026_G04_Proyecto2

Sistema de reconocimiento de lenguaje de senas basado en landmarks de mano.

## Modulos

- dataset: captura de muestras con camara y guardado en CSV.
- ml: entrenamiento, evaluacion y exportacion del modelo.
- server: API REST para inferencia del modelo entrenado.

## Flujo recomendado

1. Recolectar/actualizar dataset desde dataset/main.py.
2. Entrenar modelo con ml/training.py.
3. Levantar API con server/main.py.

## Documentacion

- Manual tecnico general: docs/README.md
- Dataset: dataset/README.md
- ML: ml/README.md
- Server: server/README.md

## Ejecucion rapida (Windows)

### 1) Dataset

```powershell
cd dataset
py -3.12 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### 2) Entrenamiento

```powershell
cd ml
py -3.12 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python training.py
```

### 3) API

```powershell
cd server
py -3.12 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python main.py
```

Swagger: http://localhost:8000/docs
