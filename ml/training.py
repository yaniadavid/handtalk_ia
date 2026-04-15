"""
Entrenamiento Final
==================================
Pipeline completo:
  1. Carga el dataset CSV
  2. Divide en train/test (80/20)
  3. Agrega copias espejadas al train  -> modelo detecta ambas manos
  4. Escala los features (StandardScaler)
  5. Augmenta el train con ruido/escala/rotacion/traslacion -> mayor robustez
  6. Entrena KNN, SVM, Random Forest y Logistic Regression
  7. Evalua con cross-validation y metricas en test
  8. Guarda el mejor modelo en model/

USO:
  python training_final.py
"""

import csv, json, math, os, sys, time
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, classification_report,
                              confusion_matrix, f1_score, precision_score, recall_score)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.svm import SVC

# ── Rutas ──────────────────────────────────────────────────────────────────────
DATASET_PATH = "../dataset/dataset/data.csv"
MODEL_DIR    = "model"
MODEL_PATH   = os.path.join(MODEL_DIR, "model.pkl")
ENCODER_PATH = os.path.join(MODEL_DIR, "label_encoder.pkl")
SCALER_PATH  = os.path.join(MODEL_DIR, "scaler.pkl")
METRICS_TXT  = os.path.join(MODEL_DIR, "metrics.txt")
METRICS_JSON = os.path.join(MODEL_DIR, "metrics.json")

# ── Hiperparámetros ────────────────────────────────────────────────────────────
TEST_SIZE        = 0.2              # 20% para test, 80% para train
RANDOM_STATE     = 42
CV_FOLDS         = 5                # folds de cross-validation

AUG_COPIES       = 4                # copias por muestra en augmentacion
AUG_NOISE_STD    = 0.012            # magnitud del ruido gaussiano
AUG_SCALE_RANGE  = (0.85, 1.15)     # rango de escala aleatoria
AUG_ROTATION_DEG = 20               # rotacion maxima en grados
AUG_TRANS_RANGE  = (-0.05, 0.05)    # rango de traslacion


# ══════════════════════════════════════════════════════════════════════════════
# 1. CARGA DEL DATASET
# ══════════════════════════════════════════════════════════════════════════════

def cargar_dataset():
    if not os.path.exists(DATASET_PATH):
        print(f"[ERROR] Dataset no encontrado: {DATASET_PATH}")
        sys.exit(1)

    labels, features = [], []
    with open(DATASET_PATH, "r") as f:
        reader = csv.reader(f)
        next(reader)
        for row in reader:
            if len(row) < 64:
                continue
            labels.append(row[0])
            features.append([float(x) for x in row[1:]])

    X = np.array(features, dtype=np.float32)
    y = np.array(labels)
    print(f"[OK] {X.shape[0]} muestras | {X.shape[1]} features | {len(set(y))} clases: {sorted(set(y))}")
    return X, y


# ══════════════════════════════════════════════════════════════════════════════
# 2. ESPEJO DE LANDMARKS  (una copia por muestra con X invertida)
# ══════════════════════════════════════════════════════════════════════════════

def _mat(row):
    # Convierte los 63 floats en matriz (21 landmarks x 3 coords)
    return np.array(row, dtype=np.float32).reshape(21, 3)

def _flat(mat):
    # Vuelve la matriz a lista de 63 floats
    return mat.flatten().tolist()

def _mirror_x(mat):
    # Invierte las coordenadas X alrededor del punto mas alejado.
    # Convierte landmarks de mano izquierda en equivalentes de mano derecha
    # y viceversa, sin alterar Y ni Z.
    out = mat.copy()
    out[:, 0] = mat[:, 0].max() - mat[:, 0]
    return out

def agregar_espejo(X_raw, y_raw):
    # Genera una copia espejada de cada muestra y la devuelve por separado.
    # Se llama antes del scaler para operar en espacio de coordenadas reales.
    X_esp = np.array([_flat(_mirror_x(_mat(r))) for r in X_raw], dtype=np.float32)
    return X_esp, y_raw.copy()


# ══════════════════════════════════════════════════════════════════════════════
# 3. AUGMENTACION DE VARIABILIDAD
# ══════════════════════════════════════════════════════════════════════════════

def _aug_noise(mat, rng):
    # Ruido gaussiano en X e Y: simula imprecision del detector de landmarks
    noise = rng.normal(0, AUG_NOISE_STD, mat.shape).astype(np.float32)
    noise[:, 2] = 0  # Z no se altera
    return mat + noise

def _aug_scale(mat, rng):
    # Escala aleatoria en X e Y: simula distintas distancias a la camara
    out = mat.copy()
    out[:, :2] *= rng.uniform(*AUG_SCALE_RANGE)
    return out

def _aug_rotate(mat, rng):
    # Rotacion 2D alrededor del centroide: simula inclinacion de la muneca
    angle = math.radians(rng.uniform(-AUG_ROTATION_DEG, AUG_ROTATION_DEG))
    ca, sa = math.cos(angle), math.sin(angle)
    out = mat.copy()
    cx, cy = mat[:, 0].mean(), mat[:, 1].mean()
    x, y = mat[:, 0] - cx, mat[:, 1] - cy
    out[:, 0] = ca * x - sa * y + cx
    out[:, 1] = sa * x + ca * y + cy
    return out

def _aug_translate(mat, rng):
    # Traslacion aleatoria en X e Y: simula distintas posiciones en el frame
    out = mat.copy()
    out[:, 0] += rng.uniform(*AUG_TRANS_RANGE)
    out[:, 1] += rng.uniform(*AUG_TRANS_RANGE)
    return out

def augmentar(X_sc, y, n_copies=AUG_COPIES):
    # Por cada muestra genera n_copies variantes aplicando entre 1 y 4
    # tecnicas en orden aleatorio. Opera sobre datos ya escalados.
    rng   = np.random.default_rng(RANDOM_STATE)
    funcs = [_aug_noise, _aug_scale, _aug_rotate, _aug_translate]

    X_out, y_out = [X_sc], [y]
    for _ in range(n_copies):
        batch = []
        for row in X_sc:
            mat = _mat(row)
            # selecciona cuantas y cuales tecnicas aplicar esta iteracion
            for idx in rng.choice(len(funcs), size=rng.integers(1, len(funcs)+1), replace=False):
                mat = funcs[idx](mat, rng)
            batch.append(_flat(mat))
        X_out.append(np.array(batch, dtype=np.float32))
        y_out.append(y)

    X_final = np.vstack(X_out)
    y_final = np.concatenate(y_out)
    # mezcla para que el orden no sesgue el entrenamiento
    idx = rng.permutation(len(X_final))
    return X_final[idx], y_final[idx]


# ══════════════════════════════════════════════════════════════════════════════
# 4. MODELOS
# ══════════════════════════════════════════════════════════════════════════════

def definir_modelos():
    # Los cuatro algoritmos requeridos por el enunciado del proyecto
    return {
        "KNN":                KNeighborsClassifier(n_neighbors=5, weights="distance", metric="euclidean"),
        "SVM":                SVC(kernel="rbf", C=10, gamma="scale", probability=True),
        "Random Forest":      RandomForestClassifier(n_estimators=100, random_state=RANDOM_STATE),
        "Logistic Regression":LogisticRegression(max_iter=1000, solver="lbfgs", random_state=RANDOM_STATE),
    }


# ══════════════════════════════════════════════════════════════════════════════
# 5. EVALUACION
# ══════════════════════════════════════════════════════════════════════════════

def evaluar(X_train, X_test, y_train, y_test, encoder):
    modelos    = definir_modelos()
    resultados = []

    # Cabecera de la tabla de resultados
    print(f"\n  {'Modelo':<22} {'Acc':>11} {'Prec':>11} {'Rec':>11} {'F1':>11}  {'Tiempo':>7}")
    print(f"  {'-'*22} {'-'*11} {'-'*11} {'-'*11} {'-'*11}  {'-'*7}")

    for nombre, modelo in modelos.items():
        t0 = time.time()
        modelo.fit(X_train, y_train)
        tiempo = time.time() - t0

        y_pred = modelo.predict(X_test)
        acc  = accuracy_score(y_test, y_pred)
        prec = precision_score(y_test, y_pred, average="weighted", zero_division=0)
        rec  = recall_score(y_test, y_pred, average="weighted", zero_division=0)
        f1   = f1_score(y_test, y_pred, average="weighted", zero_division=0)

        print(f"  {nombre:<22} {acc:>11.8f} {prec:>11.8f} {rec:>11.8f} {f1:>11.8f}  {tiempo:>6.2f}s")

        resultados.append({
            "nombre": nombre, "modelo": modelo,
            "accuracy": acc, "precision": prec, "recall": rec, "f1_score": f1,
            "confusion_matrix": confusion_matrix(y_test, y_pred),
            "classification_report": classification_report(y_test, y_pred,
                                         target_names=encoder.classes_, zero_division=0),
            "tiempo_entrenamiento": tiempo,
        })
    return resultados

def cross_validar(X_train, y_train):
    # Valida cada modelo con StratifiedKFold para medir generalizacion real
    modelos = definir_modelos()
    kf      = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_STATE)
    cv_res  = {}

    print(f"\n  {'Modelo':<22} {'F1 medio':>13} {'std':>11}")
    print(f"  {'-'*22} {'-'*13} {'-'*11}")
    for nombre, modelo in modelos.items():
        scores = cross_val_score(modelo, X_train, y_train,
                                 cv=kf, scoring="f1_weighted", n_jobs=-1)
        cv_res[nombre] = scores
        print(f"  {nombre:<22} {scores.mean():>13.8f} {scores.std():>11.8f}")
    return cv_res


# ══════════════════════════════════════════════════════════════════════════════
# 6. GUARDADO
# ══════════════════════════════════════════════════════════════════════════════

def guardar(ranking, encoder, scaler, todos):
    # ranking[0] = mejor, ranking[1] = segundo mejor
    mejor    = ranking[0]
    segundo  = ranking[1]
    os.makedirs(MODEL_DIR, exist_ok=True)

    # Archivos binarios del modelo #1
    joblib.dump(mejor["modelo"],   MODEL_PATH)
    joblib.dump(encoder,           ENCODER_PATH)
    joblib.dump(scaler,            SCALER_PATH)

    # Archivo binario del modelo #2
    joblib.dump(segundo["modelo"], os.path.join(MODEL_DIR, "model_2nd.pkl"))

    # JSON para el servidor API y otros modulos
    with open(METRICS_JSON, "w", encoding="utf-8") as f:
        json.dump({
            "mejor_modelo":      mejor["nombre"],
            "mejor_f1":          mejor["f1_score"],
            "mejor_accuracy":    mejor["accuracy"],
            "segundo_modelo":    segundo["nombre"],
            "segundo_f1":        segundo["f1_score"],
            "segundo_accuracy":  segundo["accuracy"],
            "clases":            list(encoder.classes_),
            "espejo":            True,
            "augmentacion":      True,
            "resultados": [
                {
                    "nombre":               r["nombre"],
                    "accuracy":             r["accuracy"],
                    "precision":            r["precision"],
                    "recall":               r["recall"],
                    "f1_score":             r["f1_score"],
                    "tiempo_entrenamiento": round(r["tiempo_entrenamiento"], 2),
                }
                for r in todos
            ],
        }, f, indent=2, ensure_ascii=False)

    # Reporte de texto legible
    with open(METRICS_TXT, "w", encoding="utf-8") as f:
        f.write("Reporte Final\n" + "=" * 60 + "\n\n")
        for r in todos:
            f.write(f"Modelo: {r['nombre']}\n")
            f.write(f"  Accuracy:  {r['accuracy']:.8f}\n")
            f.write(f"  Precision: {r['precision']:.8f}\n")
            f.write(f"  Recall:    {r['recall']:.8f}\n")
            f.write(f"  F1 Score:  {r['f1_score']:.8f}\n\n")
            f.write(f"  Classification Report:\n{r['classification_report']}\n")
            f.write(f"  Confusion Matrix:\n{r['confusion_matrix']}\n")
            f.write("-" * 60 + "\n\n")
        f.write(f"\n#1 MEJOR  : {mejor['nombre']}   F1={mejor['f1_score']:.8f}\n")
        f.write(f"#2 SEGUNDO: {segundo['nombre']}   F1={segundo['f1_score']:.8f}\n")

    print(f"\n[OK] Modelo #1 guardado : {MODEL_PATH}")
    print(f"[OK] Modelo #2 guardado : {os.path.join(MODEL_DIR, 'model_2nd.pkl')}")
    print(f"[OK] Metricas JSON      : {METRICS_JSON}")
    print(f"[OK] Metricas TXT       : {METRICS_TXT}")


def generar_matriz_confusion(modelo_info, encoder, sufijo=""):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        cm     = modelo_info["confusion_matrix"]
        clases = encoder.classes_
        fig, ax = plt.subplots(figsize=(10, 8))
        im = ax.imshow(cm, interpolation="nearest", cmap=plt.cm.Blues)
        ax.figure.colorbar(im, ax=ax)
        ax.set(xticks=np.arange(cm.shape[1]), yticks=np.arange(cm.shape[0]),
               xticklabels=clases, yticklabels=clases,
               title=f"Confusion Matrix - {modelo_info['nombre']}",
               ylabel="Real", xlabel="Predicha")
        plt.setp(ax.get_xticklabels(), rotation=45, ha="right", rotation_mode="anchor")
        thresh = cm.max() / 2.0
        for i in range(cm.shape[0]):
            for j in range(cm.shape[1]):
                ax.text(j, i, format(cm[i, j], "d"), ha="center", va="center",
                        color="white" if cm[i, j] > thresh else "black")
        fig.tight_layout()
        img_path = os.path.join(MODEL_DIR, f"confusion_matrix{sufijo}.png")
        plt.savefig(img_path, dpi=150)
        plt.close()
        print(f"[OK] Matriz de confusion: {img_path}")
    except ImportError:
        print("[!] matplotlib no disponible, se omite la imagen.")


# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("=" * 60)
    print("Entrenamiento Final")
    print("=" * 60)

    # 1. Cargar datos crudos
    X, y = cargar_dataset()

    # 2. Codificar etiquetas (texto -> enteros)
    encoder = LabelEncoder()
    y_enc   = encoder.fit_transform(y)

    # 3. Dividir en train y test; el test NO se toca en ningun paso siguiente
    X_train_raw, X_test_raw, y_train, y_test = train_test_split(
        X, y_enc, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y_enc
    )
    print(f"\n  Train: {len(y_train)} muestras  |  Test: {len(y_test)} muestras")

    # 4. Agregar copias espejadas al train (antes del scaler, en coordenadas reales)
    X_mirror, y_mirror = agregar_espejo(X_train_raw, y_train)
    X_train_raw = np.vstack([X_train_raw, X_mirror])
    y_train     = np.concatenate([y_train, y_mirror])
    print(f"  Train tras espejo: {len(y_train)} muestras (x2)")

    # 5. Escalar: ajustar el scaler SOLO con los originales para no sesgar estadisticas,
    #    luego aplicarlo a todo (originales + espejados)
    scaler      = StandardScaler().fit(X_train_raw[:len(y_train)//2])
    X_train_sc  = scaler.transform(X_train_raw)
    X_test_sc   = scaler.transform(X_test_raw)

    # 6. Augmentar el train escalado con variaciones de ruido/escala/rotacion/traslacion
    print(f"\n[...] Generando datos augmentados ({AUG_COPIES} copias)...")
    t0 = time.time()
    X_train_aug, y_train_aug = augmentar(X_train_sc, y_train)
    print(f"[OK]  Train final: {len(y_train)} -> {len(y_train_aug)} muestras  ({time.time()-t0:.1f}s)")

    # 7. Cross-validation sobre el train aumentado
    print(f"\n{'=' * 60}")
    print(f"  Cross-Validation {CV_FOLDS}-fold")
    print(f"{'=' * 60}")
    cv_resultados = cross_validar(X_train_aug, y_train_aug)

    # 8. Entrenar todos los modelos y medir en el test fijo
    print(f"\n{'=' * 60}")
    print(f"  Evaluacion en Test")
    print(f"{'=' * 60}")
    resultados = evaluar(X_train_aug, X_test_sc, y_train_aug, y_test, encoder)

    # 9. Ordenar todos los modelos por (F1, accuracy, precision) sin redondear.
    #    El orden garantiza desempate correcto con valores float64 completos.
    ranking = sorted(resultados,
                     key=lambda r: (r["f1_score"], r["accuracy"], r["precision"]),
                     reverse=True)
    mejor   = ranking[0]
    segundo = ranking[1]

    print(f"\n  #1 Mejor  : {mejor['nombre']:<22} F1={mejor['f1_score']:.8f}")
    print(f"  #2 Segundo: {segundo['nombre']:<22} F1={segundo['f1_score']:.8f}")

    # 10. Guardar modelos, encoder, scaler y metricas
    guardar(ranking, encoder, scaler, resultados)
    generar_matriz_confusion(mejor,   encoder, sufijo="")
    generar_matriz_confusion(segundo, encoder, sufijo="_2nd")

    print(f"\n{'=' * 60}")
    print(f"  COMPLETADO  ->  {MODEL_DIR}/")
    print(f"{'=' * 60}")
