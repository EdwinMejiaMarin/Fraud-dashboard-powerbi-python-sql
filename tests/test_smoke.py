"""Pruebas de humo del proyecto: integridad de marts, métricas y dashboard."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MARTS = ROOT / "data" / "processed" / "marts"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"


def _mart(name: str) -> pd.DataFrame:
    return pd.read_csv(MARTS / f"{name}.csv")


def test_dims_sin_datos_sensibles():
    cards = pd.read_csv(ROOT / "data" / "processed" / "dim_cards.csv")
    assert "card_number" not in cards.columns
    assert "cvv" not in cards.columns
    assert {"card_last4", "card_brand", "card_type"}.issubset(cards.columns)
    assert len(cards) == 6146


def test_kpis_coherentes_con_marts():
    kpi = _mart("mart_kpis").iloc[0]
    anual = _mart("mart_fraude_anual")
    canal = _mart("mart_fraude_canal")
    monto = _mart("mart_fraude_monto")

    assert int(kpi["fraudes"]) == int(anual["fraudes"].sum())
    assert int(kpi["transacciones_etiquetadas"]) == int(anual["etiquetadas"].sum())
    assert int(kpi["fraudes"]) == int(canal["fraudes"].sum())
    assert int(kpi["total_transacciones"]) == int(anual["transacciones"].sum())
    assert int(kpi["transacciones_etiquetadas"]) == int(monto["etiquetadas"].sum())
    assert int(kpi["fraudes"]) == int(monto["fraudes"].sum())
    assert abs(kpi["tasa_fraude_pct"] - kpi["fraudes"] / kpi["transacciones_etiquetadas"] * 100) < 0.01


def test_tasas_por_canal_ordenadas():
    canal = _mart("mart_fraude_canal").set_index("canal")
    online = canal.loc["Online Transaction", "tasa_fraude_pct"]
    chip = canal.loc["Chip Transaction", "tasa_fraude_pct"]
    swipe = canal.loc["Swipe Transaction", "tasa_fraude_pct"]
    assert online > chip > swipe > 0


def test_powerbi_modelo_estrella():
    bi = ROOT / "powerbi" / "modelo_estrella"
    for f in [
        "fact_transacciones_muestra.csv", "dim_users.csv", "dim_cards.csv",
        "dim_mcc.csv", "dim_date.csv", "dim_channel.csv",
    ]:
        assert (bi / f).exists(), f"Falta {f}"
    fact = pd.read_csv(bi / "fact_transacciones_muestra.csv")
    assert len(fact) == 100_000
    assert {"id", "txn_date", "client_id", "card_id", "amount", "use_chip", "mcc", "is_fraud", "is_labeled"}.issubset(fact.columns)
    assert fact["id"].is_unique


def test_metricas_modelo():
    metrics = json.loads((REPORTS / "metrics_modelo.json").read_text(encoding="utf-8"))
    mejor = metrics["mejor_modelo"]
    assert mejor in metrics["modelos"]
    # El modelo se elige por PR-AUC en validación (nunca por test)
    pr_aucs = {k: v["pr_auc_validacion"] for k, v in metrics["modelos"].items()}
    assert pr_aucs[mejor] == max(pr_aucs.values())
    assert metrics["datos"]["test"]["fraudes"] == 1360
    assert metrics["datos"]["validacion"]["fraudes"] == 1629
    hgb = metrics["modelos"][mejor]
    assert 0.5 < hgb["roc_auc_test"] <= 1.0
    assert 0.3 < hgb["pr_auc_test"] <= 1.0
    assert 0.0 < hgb["umbral_f1_validacion"] < 1.0
    thr = hgb["test_umbral_f1"]
    assert thr["tp"] + thr["fn"] == 1360
    assert thr["tp"] + thr["fp"] + thr["fn"] + thr["tn"] == metrics["datos"]["test"]["filas"]
    assert thr["precision"] == round(thr["tp"] / (thr["tp"] + thr["fp"]), 4)
    assert thr["recall"] == round(thr["tp"] / (thr["tp"] + thr["fn"]), 4)
    assert len(metrics["importancia_variables"]) == 23


def test_figuras_generadas():
    esperadas = [
        "01_fraude_anual.png", "02_fraude_canal.png", "03_fraude_mensual.png",
        "04_top_mcc_tasa.png", "05_top_mcc_fraudes.png", "06_distribucion_monto.png",
        "07_heatmap_hora_dia.png", "08_fraude_region.png", "09_fraude_tarjeta_errores.png",
        "10_curva_pr.png", "11_curva_roc.png", "12_matriz_confusion.png",
        "13_importancia_variables.png", "14_umbral_precision_recall.png", "15_distribucion_scores.png",
        "dashboard_preview.png",
    ]
    for fig in esperadas:
        p = FIGURES / fig
        assert p.exists() and p.stat().st_size > 10_000, f"Figura faltante o vacía: {fig}"


def test_notebooks_y_documentacion():
    for nb in ("01_analisis_exploratorio.ipynb", "02_modelado_fraude.ipynb"):
        assert (ROOT / "notebooks" / nb).exists(), nb
    for doc in (
        "README.md", "docs/metodologia.md", "docs/hallazgos.md", "docs/arquitectura.md",
        "docs/diccionario_datos.md", "docs/guia_power_bi.md",
    ):
        assert (ROOT / doc).exists(), doc
