# Dataset — Recoleccion de Senas

Captura landmarks de la mano con la camara y los guarda en `dataset/data.csv`.

## Crear el entorno virtual

```bash
py -3.12 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

> Requiere descargar `hand_landmarker.task` en esta carpeta:
> ```powershell
> Invoke-WebRequest -Uri "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task" -OutFile "hand_landmarker.task"
> ```

## Levantar

```bash
venv\Scripts\activate
python main.py
```

## Controles

| Tecla | Accion |
|---|---|
| `1`–`13` | Seleccionar seña |
| `S` | Iniciar / pausar captura |
| `N` | Siguiente seña |
| `Q` | Salir y guardar |
