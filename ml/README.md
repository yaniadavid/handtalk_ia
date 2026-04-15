# ML — Entrenamiento del Modelo

Entrena los modelos de clasificacion de señas y guarda el mejor en `model/`.

## Crear el entorno virtual

```bash
py -3.12 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Entrenar

```bash
venv\Scripts\activate
python training_final.py
```

Genera en `model/`:
- `model.pkl` — modelo #1
- `model_2nd.pkl` — modelo #2
- `label_encoder.pkl` — codificador de etiquetas
- `scaler.pkl` — normalizador de features
- `metrics.json` — metricas de todos los modelos
- `confusion_matrix.png` — matriz de confusion del #1
- `confusion_matrix_2nd.png` — matriz de confusion del #2

## Inferencia en tiempo real (opcional)

```bash
venv\Scripts\activate
python model.py
```

> Requiere `hand_landmarker.task` en esta carpeta (copiarlo desde `dataset/`).
