"""Entrenamiento y evaluación de modelos de detección de fraude.

Enfoque:
  - Split temporal: train (< 2018, todas las clases positivas + muestra de negativos),
    validación (2018, completo) y test (2019, completo).
  - Baseline: regresión logística con class_weight='balanced'.
  - Modelo principal: HistGradientBoostingClassifier con class_weight='balanced'.
  - Métricas: ROC-AUC, PR-AUC (average precision), precisión/recall/F1 y matriz de confusión
    a distintos umbrales. El umbral se selecciona en validación, nunca en test.

Uso:
    python -m src.model
"""
from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    average_precision_score,
    confusion_matrix,
    precision_recall_curve,
    precision_recall_fscore_support,
    roc_auc_score,
    roc_curve,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.config import (
    DIM_CARDS_CSV,
    DIM_USERS_CSV,
    FIGURES_DIR,
    MODELS_DIR,
    RESULTADOS_DIR,
    SEED,
    TRANSACTIONS_PARQUET,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("model")

# Paleta
NAVY, BLUE, ORANGE, TEAL, GOLD, SLATE = "#0B1F3A", "#0F4C81", "#E4572E", "#17BEBB", "#FFC914", "#6C757D"

plt.rcParams.update(
    {
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#D9DEE5",
        "axes.labelcolor": NAVY,
        "axes.titlecolor": NAVY,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.labelsize": 11,
        "xtick.color": NAVY,
        "ytick.color": NAVY,
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": "#E6EAF0",
        "grid.linewidth": 0.8,
        "axes.axisbelow": True,
        "figure.dpi": 110,
        "savefig.dpi": 150,
        "savefig.bbox": "tight",
        "legend.frameon": False,
    }
)

N_TRAIN_NEGATIVES = 600_000
HGB_MAX_ITER = 400
FEATURES_SQL = r"""
CREATE OR REPLACE VIEW features AS
SELECT
    t.id,
    t.txn_date,
    t.is_fraud,
    t.amount AS monto,
    EXTRACT(hour FROM t.txn_date)::INT AS hora,
    EXTRACT(dow FROM t.txn_date)::INT AS dia_semana,
    EXTRACT(month FROM t.txn_date)::INT AS mes,
    CASE WHEN EXTRACT(dow FROM t.txn_date) IN (0, 6) THEN 1 ELSE 0 END AS fin_de_semana,
    CASE WHEN t.amount < 0 THEN 1 ELSE 0 END AS es_devolucion,
    t.use_chip AS canal,
    CASE WHEN t.errors IS NULL THEN 0 ELSE 1 END AS tiene_error,
    CASE
        WHEN t.errors IS NULL THEN 'sin_error'
        WHEN t.errors = 'Bad CVV' THEN 'bad_cvv'
        WHEN t.errors = 'Bad PIN' THEN 'bad_pin'
        WHEN t.errors = 'Bad Expiration' THEN 'bad_expiracion'
        WHEN t.errors = 'Bad Card Number' THEN 'bad_numero_tarjeta'
        WHEN t.errors = 'Insufficient Balance' THEN 'saldo_insuficiente'
        WHEN t.errors = 'Technical Glitch' THEN 'falla_tecnica'
        WHEN t.errors = 'Bad Zipcode' THEN 'bad_zipcode'
        WHEN contains(t.errors, ',') THEN 'multiple'
        ELSE 'otro'
    END AS tipo_error,
    COALESCE(t.merchant_state, 'Desconocido') AS estado,
    CAST(t.mcc AS VARCHAR) AS mcc,
    k.card_brand AS marca_tarjeta,
    k.card_type AS tipo_tarjeta,
    k.has_chip AS tiene_chip,
    k.num_cards_issued AS tarjetas_emitidas,
    k.credit_limit AS limite_credito,
    GREATEST(EXTRACT(year FROM t.txn_date)::INT - k.acct_open_year, 0) AS antiguedad_tarjeta,
    u.current_age AS edad,
    u.gender AS genero,
    u.yearly_income AS ingreso_anual,
    u.total_debt AS deuda_total,
    u.credit_score AS puntaje_credito,
    COALESCE(u.debt_to_income, 0) AS deuda_ingreso,
    u.num_credit_cards AS num_tarjetas
FROM transactions_clean t
JOIN dim_cards k ON k.id = t.card_id
JOIN dim_users u ON u.id = t.client_id
WHERE t.is_labeled = 1
"""

NUMERIC = [
    "monto", "hora", "dia_semana", "mes", "fin_de_semana", "es_devolucion", "tiene_error",
    "tarjetas_emitidas", "limite_credito", "antiguedad_tarjeta", "edad", "ingreso_anual",
    "deuda_total", "puntaje_credito", "deuda_ingreso", "num_tarjetas",
]
CATEGORICAL = [
    "canal", "tipo_error", "estado", "mcc", "marca_tarjeta", "tipo_tarjeta", "tiene_chip",
]
FEATURE_LABELS = {
    "monto": "Monto de la transacción",
    "hora": "Hora del día",
    "dia_semana": "Día de la semana",
    "mes": "Mes",
    "fin_de_semana": "Fin de semana",
    "es_devolucion": "Es devolución (monto negativo)",
    "tiene_error": "Transacción con error",
    "tarjetas_emitidas": "Tarjetas emitidas al cliente",
    "limite_credito": "Límite de crédito",
    "antiguedad_tarjeta": "Antigüedad de la tarjeta (años)",
    "edad": "Edad del cliente",
    "ingreso_anual": "Ingreso anual",
    "deuda_total": "Deuda total",
    "puntaje_credito": "Puntaje de crédito",
    "deuda_ingreso": "Relación deuda / ingreso",
    "num_tarjetas": "N° de tarjetas del cliente",
    "canal": "Canal de pago",
    "tipo_error": "Tipo de error",
    "estado": "Estado / país del comercio",
    "mcc": "Categoría MCC del comercio",
    "marca_tarjeta": "Marca de tarjeta",
    "tipo_tarjeta": "Tipo de tarjeta",
    "tiene_chip": "Tarjeta con chip",
}


def _sql_path(p: Path) -> str:
    return p.as_posix().replace("'", "''")


def load_splits() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Carga train/validación/test con split temporal desde el parquet limpio."""
    con = duckdb.connect()
    con.execute("PRAGMA threads=6")
    con.execute(f"CREATE VIEW transactions_clean AS SELECT * FROM read_parquet('{_sql_path(TRANSACTIONS_PARQUET)}')")
    con.execute(f"CREATE VIEW dim_cards AS SELECT * FROM read_csv_auto('{_sql_path(DIM_CARDS_CSV)}', header=true)")
    con.execute(f"CREATE VIEW dim_users AS SELECT * FROM read_csv_auto('{_sql_path(DIM_USERS_CSV)}', header=true)")
    con.execute(FEATURES_SQL)

    log.info("Extrayendo conjuntos temporales (puede tardar ~1 min)...")
    train = con.execute(
        f"""
        SELECT * FROM (
            SELECT * FROM features WHERE txn_date < TIMESTAMP '2018-01-01' AND is_fraud = 1
            UNION ALL
            (
                SELECT * FROM features
                WHERE txn_date < TIMESTAMP '2018-01-01' AND is_fraud = 0
                ORDER BY hash(id, {SEED})
                LIMIT {N_TRAIN_NEGATIVES}
            )
        )
        ORDER BY id
        """
    ).fetchdf()
    val = con.execute(
        "SELECT * FROM features WHERE txn_date >= TIMESTAMP '2018-01-01' "
        "AND txn_date < TIMESTAMP '2019-01-01' ORDER BY id"
    ).fetchdf()
    test = con.execute(
        "SELECT * FROM features WHERE txn_date >= TIMESTAMP '2019-01-01' ORDER BY id"
    ).fetchdf()
    con.close()
    for name, df in (("train", train), ("validacion", val), ("test", test)):
        log.info(
            "  %-10s filas=%s fraudes=%s tasa=%.3f%%",
            name, f"{len(df):,}", f"{int(df['is_fraud'].sum()):,}", df["is_fraud"].mean() * 100,
        )
    return train, val, test


def build_categories(*dfs: pd.DataFrame) -> dict[str, list[str]]:
    cats: dict[str, list[str]] = {}
    for col in CATEGORICAL:
        values = pd.concat([df[col].astype(str) for df in dfs], ignore_index=True)
        cats[col] = sorted(values.unique().tolist())
    return cats


def make_hgb_matrix(df: pd.DataFrame, categories: dict[str, list[str]]) -> pd.DataFrame:
    X = pd.DataFrame(index=df.index)
    for col in NUMERIC:
        X[col] = pd.to_numeric(df[col], errors="coerce").astype(float)
    for col in CATEGORICAL:
        X[col] = pd.Categorical(df[col].astype(str), categories=categories[col]).codes.astype(float)
    return X


def make_lr_matrix(df: pd.DataFrame) -> pd.DataFrame:
    X = pd.DataFrame(index=df.index)
    for col in NUMERIC:
        X[col] = pd.to_numeric(df[col], errors="coerce").astype(float)
    for col in CATEGORICAL:
        X[col] = df[col].astype(str)
    return X


def best_f1_threshold(y_true: np.ndarray, prob: np.ndarray) -> tuple[float, float]:
    precision, recall, thresholds = precision_recall_curve(y_true, prob)
    f1 = 2 * precision[:-1] * recall[:-1] / np.maximum(precision[:-1] + recall[:-1], 1e-12)
    idx = int(np.argmax(f1))
    return float(thresholds[idx]), float(f1[idx])


def recall_target_threshold(y_true: np.ndarray, prob: np.ndarray, target: float = 0.80) -> float:
    precision, recall, thresholds = precision_recall_curve(y_true, prob)
    mask = recall[:-1] >= target
    if not mask.any():
        return 0.5
    # Entre los umbrales que logran el recall objetivo, el de mayor precisión
    precision_valid = np.where(mask, precision[:-1], -1.0)
    idx = int(np.argmax(precision_valid))
    return float(thresholds[idx])


def metrics_at(y_true: np.ndarray, prob: np.ndarray, threshold: float) -> dict:
    pred = (prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, pred, labels=[0, 1]).ravel()
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_true, pred, average="binary", zero_division=0
    )
    alerts = int(tp + fp)
    return {
        "umbral": round(float(threshold), 6),
        "tp": int(tp), "fp": int(fp), "fn": int(fn), "tn": int(tn),
        "precision": round(float(precision), 4),
        "recall": round(float(recall), 4),
        "f1": round(float(f1), 4),
        "accuracy": round(float((tp + tn) / max(len(y_true), 1)), 6),
        "alertas": alerts,
        "tasa_alerta_pct": round(alerts / max(len(y_true), 1) * 100, 4),
        "fraudes_no_detectados": int(fn),
    }


DISPLAY_NAMES = {
    "Regresion Logistica": "Regresión Logística",
    "HistGradientBoosting": "HistGradientBoosting",
}
COLORES_MODELOS = {"Regresion Logistica": TEAL, "HistGradientBoosting": ORANGE}


def evaluate_model(name: str, y_val: np.ndarray, p_val: np.ndarray, y_test: np.ndarray, p_test: np.ndarray) -> dict:
    thr_f1, _ = best_f1_threshold(y_val, p_val)
    thr_recall = recall_target_threshold(y_val, p_val, 0.80)
    result = {
        "roc_auc_test": round(float(roc_auc_score(y_test, p_test)), 4),
        "pr_auc_test": round(float(average_precision_score(y_test, p_test)), 4),
        "roc_auc_validacion": round(float(roc_auc_score(y_val, p_val)), 4),
        "pr_auc_validacion": round(float(average_precision_score(y_val, p_val)), 4),
        "umbral_f1_validacion": round(thr_f1, 6),
        "umbral_recall80_validacion": round(thr_recall, 6),
        "validacion_f1": metrics_at(y_val, p_val, thr_f1),
        "test_umbral_0_5": metrics_at(y_test, p_test, 0.5),
        "test_umbral_f1": metrics_at(y_test, p_test, thr_f1),
        "test_umbral_recall80": metrics_at(y_test, p_test, thr_recall),
    }
    log.info(
        "%-24s val PR-AUC=%.4f | test ROC-AUC=%.4f PR-AUC=%.4f | umbral F1(val)=%.4f -> "
        "recall=%.3f precision=%.3f F1=%.3f",
        name, result["pr_auc_validacion"], result["roc_auc_test"], result["pr_auc_test"], thr_f1,
        result["test_umbral_f1"]["recall"], result["test_umbral_f1"]["precision"],
        result["test_umbral_f1"]["f1"],
    )
    return result


def plot_model_figures(
    results: dict, best_name: str, y_val: np.ndarray, p_val_best: np.ndarray,
    y_test: np.ndarray, p_test: dict[str, np.ndarray], importance: pd.DataFrame,
) -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    # 1) Curva Precisión-Recall
    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    for name, p in p_test.items():
        precision, recall, _ = precision_recall_curve(y_test, p)
        ap = results[name]["pr_auc_test"]
        ax.plot(recall, precision, color=COLORES_MODELOS[name], lw=2.4,
                label=f"{DISPLAY_NAMES[name]} (PR-AUC = {ap:.3f})")
    prevalence = y_test.mean()
    ax.axhline(prevalence, color=SLATE, ls="--", lw=1.2, label=f"Línea base (prevalencia = {prevalence*100:.3f}%)")
    ax.set_xlabel("Recall (sensibilidad)")
    ax.set_ylabel("Precisión")
    ax.set_xlim(0, 1.01)
    ax.set_ylim(0, 1.02)
    ax.set_title("Curva Precisión-Recall en test (2019)")
    ax.legend(loc="upper right", fontsize=9)
    fig.savefig(FIGURES_DIR / "10_curva_pr.png")
    plt.close(fig)

    # 2) Curva ROC
    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    for name, p in p_test.items():
        fpr, tpr, _ = roc_curve(y_test, p)
        ax.plot(fpr, tpr, color=COLORES_MODELOS[name], lw=2.4,
                label=f"{DISPLAY_NAMES[name]} (AUC = {results[name]['roc_auc_test']:.3f})")
    ax.plot([0, 1], [0, 1], color=SLATE, ls="--", lw=1.2, label="Azar (AUC = 0.500)")
    ax.set_xlabel("Tasa de falsos positivos")
    ax.set_ylabel("Tasa de verdaderos positivos (recall)")
    ax.set_xlim(0, 1.01)
    ax.set_ylim(0, 1.02)
    ax.set_title("Curva ROC en test (2019)")
    ax.legend(loc="lower right", fontsize=9)
    fig.savefig(FIGURES_DIR / "11_curva_roc.png")
    plt.close(fig)

    # 3) Matriz de confusión del mejor modelo con el umbral recomendado
    best = results[best_name]
    thr = best["umbral_f1_validacion"]
    pred = (p_test[best_name] >= thr).astype(int)
    cm = confusion_matrix(y_test, pred, labels=[0, 1])
    fig, ax = plt.subplots(figsize=(6.2, 5.2))
    disp = ConfusionMatrixDisplay(cm, display_labels=["No fraude", "Fraude"])
    disp.plot(ax=ax, cmap="Blues", colorbar=False, values_format=",d")
    for row in disp.text_:
        for txt in row:
            txt.set_fontsize(12)
            txt.set_fontweight("bold")
    ax.set_title(f"Matriz de confusión - {DISPLAY_NAMES[best_name]} (test 2019)\nUmbral = {thr:.4f} (F1 en validación)")
    ax.grid(False)
    fig.savefig(FIGURES_DIR / "12_matriz_confusion.png")
    plt.close(fig)

    # 4) Importancia por permutación
    top = importance.head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9.5, 6))
    ax.barh(top["variable"], top["importancia_media"], xerr=top["importancia_std"], color=NAVY, height=0.65, capsize=3)
    ax.set_xlabel("Caída media de PR-AUC al permutar la variable")
    ax.set_title(f"Importancia de variables - {DISPLAY_NAMES[best_name]}\n(permutación sobre muestra de test)")
    fig.savefig(FIGURES_DIR / "13_importancia_variables.png")
    plt.close(fig)

    # 5) Trade-off de umbral en validación (mejor modelo)
    thr_f1 = best["umbral_f1_validacion"]
    thr_r80 = best["umbral_recall80_validacion"]
    precision, recall, thresholds = precision_recall_curve(y_val, p_val_best)
    f1 = 2 * precision[:-1] * recall[:-1] / np.maximum(precision[:-1] + recall[:-1], 1e-12)
    n_pts = min(len(thresholds), len(precision) - 1)
    thr_curve, prec_curve, rec_curve, f1_curve = (
        thresholds[:n_pts], precision[:n_pts], recall[:n_pts], f1[:n_pts]
    )
    mask = thr_curve <= 0.99
    fig, ax = plt.subplots(figsize=(9.5, 5))
    ax.plot(thr_curve[mask], prec_curve[mask], color=BLUE, lw=2, label="Precisión")
    ax.plot(thr_curve[mask], rec_curve[mask], color=TEAL, lw=2, label="Recall")
    ax.plot(thr_curve[mask], f1_curve[mask], color=ORANGE, lw=2.5, label="F1")
    ax.axvline(thr_f1, color=ORANGE, ls=":", lw=1.6)
    ax.axvline(thr_r80, color=SLATE, ls=":", lw=1.6)
    ax.annotate(f"Umbral F1 = {thr_f1:.3f}", (thr_f1, 0.08), xytext=(6, 0), textcoords="offset points",
                color=ORANGE, fontsize=9, fontweight="bold")
    ax.annotate(f"Umbral recall≥80% = {thr_r80:.3f}", (thr_r80, 0.02), xytext=(6, 0),
                textcoords="offset points", color=SLATE, fontsize=9)
    ax.set_xlim(0, 0.99)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel("Umbral de probabilidad")
    ax.set_ylabel("Métrica")
    ax.set_title(f"Selección de umbral en validación (2018) - {DISPLAY_NAMES[best_name]}")
    ax.legend(loc="center right")
    fig.savefig(FIGURES_DIR / "14_umbral_precision_recall.png")
    plt.close(fig)

    # 6) Distribución de scores del mejor modelo
    fig, ax = plt.subplots(figsize=(9, 4.6))
    bins = np.linspace(0, 1, 51)
    p_best = p_test[best_name]
    ax.hist(p_best[y_test == 0], bins=bins, color=NAVY, alpha=0.75, label="No fraude (test)", density=True)
    ax.hist(p_best[y_test == 1], bins=bins, color=ORANGE, alpha=0.85, label="Fraude (test)", density=True)
    ax.set_yscale("log")
    ax.set_xlabel("Probabilidad estimada de fraude")
    ax.set_ylabel("Densidad (escala log)")
    ax.set_title(f"Distribución de probabilidades estimadas por clase (test 2019) - {DISPLAY_NAMES[best_name]}")
    ax.legend(loc="upper center")
    fig.savefig(FIGURES_DIR / "15_distribucion_scores.png")
    plt.close(fig)


def main() -> None:
    t0 = time.time()
    RESULTADOS_DIR.mkdir(parents=True, exist_ok=True)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    train, val, test = load_splits()
    categories = build_categories(train, val, test)
    y_train = train["is_fraud"].astype(int).to_numpy()
    y_val = val["is_fraud"].astype(int).to_numpy()
    y_test = test["is_fraud"].astype(int).to_numpy()

    # --- Baseline: Regresión Logística ---
    log.info("Entrenando Regresión Logística (baseline)...")
    t1 = time.time()
    X_train_lr = make_lr_matrix(train)
    X_val_lr = make_lr_matrix(val)
    X_test_lr = make_lr_matrix(test)
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]), NUMERIC),
            ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=10), CATEGORICAL),
        ],
        sparse_threshold=1.0,
    )
    lr_model = Pipeline(
        [
            ("prep", preprocessor),
            ("clf", LogisticRegression(max_iter=500, class_weight="balanced", C=1.0, random_state=SEED)),
        ]
    )
    lr_model.fit(X_train_lr, y_train)
    log.info("  Regresión Logística entrenada en %.1fs", time.time() - t1)
    p_val_lr = lr_model.predict_proba(X_val_lr)[:, 1]
    p_test_lr = lr_model.predict_proba(X_test_lr)[:, 1]
    results = {}
    results["Regresion Logistica"] = evaluate_model("Regresion Logistica", y_val, p_val_lr, y_test, p_test_lr)

    # --- Modelo principal: HistGradientBoosting ---
    log.info("Entrenando HistGradientBoosting...")
    t2 = time.time()
    X_train_hgb = make_hgb_matrix(train, categories)
    X_val_hgb = make_hgb_matrix(val, categories)
    X_test_hgb = make_hgb_matrix(test, categories)
    cat_idx = [X_train_hgb.columns.get_loc(c) for c in CATEGORICAL]
    hgb_model = HistGradientBoostingClassifier(
        max_iter=HGB_MAX_ITER,
        learning_rate=0.08,
        max_leaf_nodes=31,
        min_samples_leaf=40,
        l2_regularization=1.0,
        class_weight="balanced",
        categorical_features=cat_idx,
        early_stopping=True,
        validation_fraction=0.1,
        n_iter_no_change=25,
        random_state=SEED,
        verbose=0,
    )
    hgb_model.fit(X_train_hgb, y_train)
    log.info("  HGB entrenado en %.1fs (iteraciones=%s)", time.time() - t2, hgb_model.n_iter_)
    p_val_hgb = hgb_model.predict_proba(X_val_hgb)[:, 1]
    p_test_hgb = hgb_model.predict_proba(X_test_hgb)[:, 1]
    results["HistGradientBoosting"] = evaluate_model(
        "HistGradientBoosting", y_val, p_val_hgb, y_test, p_test_hgb
    )

    # --- Selección del mejor modelo (por PR-AUC en validación, sin mirar test) ---
    mejor = max(results, key=lambda name: results[name]["pr_auc_validacion"])
    log.info("Mejor modelo por PR-AUC de validación (2018): %s", DISPLAY_NAMES[mejor])

    # --- Importancia por permutación sobre muestra estratificada del test ---
    log.info("Calculando importancia por permutación del mejor modelo...")
    t3 = time.time()
    rng = np.random.default_rng(SEED)
    idx_pos = np.where(y_test == 1)[0]
    idx_neg = rng.choice(np.where(y_test == 0)[0], size=25_000 - len(idx_pos), replace=False)
    idx_imp = np.concatenate([idx_pos, idx_neg])
    if mejor == "HistGradientBoosting":
        imp_model = hgb_model
        X_imp = X_test_hgb.iloc[idx_imp]
    else:
        imp_model = lr_model
        X_imp = X_test_lr.iloc[idx_imp]
    y_imp = y_test[idx_imp]
    perm = permutation_importance(
        imp_model, X_imp, y_imp, scoring="average_precision",
        n_repeats=3, random_state=SEED, n_jobs=-1,
    )
    importance = (
        pd.DataFrame(
            {
                "variable_codigo": X_imp.columns,
                "importancia_media": perm.importances_mean,
                "importancia_std": perm.importances_std,
            }
        )
        .assign(variable=lambda d: d["variable_codigo"].map(FEATURE_LABELS))
        .sort_values("importancia_media", ascending=False)
        .reset_index(drop=True)
    )
    importance[["variable", "variable_codigo", "importancia_media", "importancia_std"]].to_csv(
        RESULTADOS_DIR / "importancia_variables.csv", index=False, encoding="utf-8", lineterminator="\n"
    )
    log.info("  Importancia calculada en %.1fs", time.time() - t3)

    # --- Umbrales y comparación ---
    rows = []
    for model_name, res in results.items():
        for escenario, key in (
            ("Umbral 0.5", "test_umbral_0_5"),
            ("Umbral F1 (validación)", "test_umbral_f1"),
            ("Umbral recall>=80% (validación)", "test_umbral_recall80"),
        ):
            row = {"modelo": model_name, "escenario": escenario}
            row.update(res[key])
            rows.append(row)
    thresholds_df = pd.DataFrame(rows)
    thresholds_df.to_csv(RESULTADOS_DIR / "umbrales_modelo.csv", index=False, encoding="utf-8", lineterminator="\n")

    comparison = pd.DataFrame(
        [
            {
                "modelo": name,
                "roc_auc_validacion": res["roc_auc_validacion"],
                "pr_auc_validacion": res["pr_auc_validacion"],
                "roc_auc_test": res["roc_auc_test"],
                "pr_auc_test": res["pr_auc_test"],
                "umbral_f1_val": res["umbral_f1_validacion"],
                "umbral_recall80_val": res["umbral_recall80_validacion"],
                "recall_test_f1": res["test_umbral_f1"]["recall"],
                "precision_test_f1": res["test_umbral_f1"]["precision"],
                "f1_test": res["test_umbral_f1"]["f1"],
                "alertas_test": res["test_umbral_f1"]["alertas"],
                "tasa_alerta_test_pct": res["test_umbral_f1"]["tasa_alerta_pct"],
            }
            for name, res in results.items()
        ]
    )
    comparison.to_csv(RESULTADOS_DIR / "comparacion_modelos.csv", index=False, encoding="utf-8", lineterminator="\n")

    # Predicciones del mejor modelo en test para distribución de scores
    p_test_best = p_test_lr if mejor == "Regresion Logistica" else p_test_hgb
    p_val_best = p_val_lr if mejor == "Regresion Logistica" else p_val_hgb

    hist_rows = []
    bins = np.linspace(0, 1, 51)
    for label, mask in (("No fraude", y_test == 0), ("Fraude", y_test == 1)):
        counts, edges = np.histogram(p_test_best[mask], bins=bins)
        for c, lo, hi in zip(counts, edges[:-1], edges[1:]):
            hist_rows.append({"clase": label, "bin_inicio": round(float(lo), 2), "bin_fin": round(float(hi), 2), "transacciones": int(c)})
    pd.DataFrame(hist_rows).to_csv(RESULTADOS_DIR / "distribucion_scores.csv", index=False, encoding="utf-8", lineterminator="\n")

    # --- Figuras ---
    plot_model_figures(
        results, mejor, y_val, p_val_best, y_test,
        {"Regresion Logistica": p_test_lr, "HistGradientBoosting": p_test_hgb},
        importance,
    )

    # --- Métricas JSON ---
    metrics = {
        "generado_utc": datetime.now(timezone.utc).isoformat(),
        "datos": {
            "train": {"filas": int(len(train)), "fraudes": int(y_train.sum()), "descripcion": "2010-2017: todos los fraudes + 600.000 no fraude muestreados"},
            "validacion": {"filas": int(len(val)), "fraudes": int(y_val.sum()), "descripcion": "2018 completo (etiquetados)"},
            "test": {"filas": int(len(test)), "fraudes": int(y_test.sum()), "descripcion": "2019 completo hasta 31-oct (etiquetados)"},
            "prevalencia_test_pct": round(float(y_test.mean() * 100), 4),
        },
        "features": {"numericas": NUMERIC, "categoricas": CATEGORICAL, "etiquetas": FEATURE_LABELS},
        "modelos": results,
        "mejor_modelo": mejor,
        "criterio_seleccion": "Mayor PR-AUC en validación (2018); el test (2019) solo se usa para reportar.",
        "umbral_recomendado": results[mejor]["umbral_f1_validacion"],
        "umbral_recall80": results[mejor]["umbral_recall80_validacion"],
        "importancia_variables": importance[["variable", "variable_codigo", "importancia_media", "importancia_std"]].to_dict(orient="records"),
        "iteraciones_hgb": int(hgb_model.n_iter_),
    }
    out_json = RESULTADOS_DIR / "metrics_modelo.json"
    out_json.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")

    joblib.dump(lr_model, MODELS_DIR / "fraude_logistica.joblib")
    joblib.dump(hgb_model, MODELS_DIR / "fraude_hgb.joblib")
    if mejor == "Regresion Logistica":
        joblib.dump(lr_model, MODELS_DIR / "fraude_mejor.joblib")
    else:
        joblib.dump(hgb_model, MODELS_DIR / "fraude_mejor.joblib")
    log.info("Métricas -> %s", out_json)
    log.info("Modelo final (%s) -> %s", DISPLAY_NAMES[mejor], MODELS_DIR / "fraude_mejor.joblib")
    log.info("Proceso de modelado completado en %.1fs", time.time() - t0)


if __name__ == "__main__":
    main()
