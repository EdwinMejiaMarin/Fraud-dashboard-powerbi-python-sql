"""Visualizaciones ejecutivas y extracción de hallazgos a partir de los marts.

Uso:
    python -m src.analytics
"""
from __future__ import annotations

import json
import logging

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.patches import Patch

from src.config import FIGURES_DIR, MARTS_DIR, RESULTADOS_DIR

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("analytics")

# Paleta del proyecto (coherente con el tema de Power BI)
NAVY = "#0B1F3A"
BLUE = "#0F4C81"
ORANGE = "#E4572E"
TEAL = "#17BEBB"
GOLD = "#FFC914"
SLATE = "#6C757D"
LIGHT = "#F4F6F9"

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


def load_mart(name: str) -> pd.DataFrame:
    return pd.read_csv(MARTS_DIR / f"{name}.csv")


def save(fig: plt.Figure, filename: str) -> None:
    out = FIGURES_DIR / filename
    fig.savefig(out, facecolor="white")
    plt.close(fig)
    log.info("Figura -> %s", out.relative_to(FIGURES_DIR.parent))


# ---------------------------------------------------------------------------
# Figuras EDA
# ---------------------------------------------------------------------------
def fig_fraude_anual() -> None:
    df = load_mart("mart_fraude_anual")
    fig, ax = plt.subplots(figsize=(10, 5.2))
    bars = ax.bar(df["anio"], df["fraudes"], color=NAVY, width=0.62, label="Fraudes confirmados")
    for b, v in zip(bars, df["fraudes"]):
        ax.annotate(f"{int(v):,}", (b.get_x() + b.get_width() / 2, v), xytext=(0, 4),
                    textcoords="offset points", ha="center", fontsize=8.5, color=NAVY)
    ax.set_xlabel("Año")
    ax.set_ylabel("Fraudes confirmados")
    ax.set_xticks(df["anio"])
    ax.set_ylim(0, df["fraudes"].max() * 1.18)

    ax2 = ax.twinx()
    ax2.plot(df["anio"], df["tasa_fraude_pct"], color=ORANGE, marker="o", lw=2.6,
             label="Tasa de fraude (%)")
    ax2.set_ylabel("Tasa de fraude (%)")
    ax2.set_ylim(0, max(df["tasa_fraude_pct"]) * 1.35)
    ax2.grid(False)
    ax2.spines["right"].set_visible(True)
    for x, y in zip(df["anio"], df["tasa_fraude_pct"]):
        ax2.annotate(f"{y:.3f}%", (x, y), xytext=(0, 9), textcoords="offset points",
                     ha="center", fontsize=8.5, color=ORANGE, fontweight="bold")

    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left")
    ax.set_title("Fraude por año: volumen y tasa sobre transacciones etiquetadas")
    fig.text(0.01, -0.03, "* 2019 contiene información hasta el 31 de octubre. "
             "La tasa usa como denominador las transacciones con etiqueta (67% del total).",
             fontsize=8.5, color=SLATE)
    save(fig, "01_fraude_anual.png")


def fig_fraude_canal() -> None:
    df = load_mart("mart_fraude_canal").sort_values("tasa_fraude_pct")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8), gridspec_kw={"width_ratios": [1.5, 1]})
    colors = [TEAL if c == "Presencial" else ORANGE for c in df["grupo_canal"]]
    bars = ax1.barh(df["canal_etiqueta"], df["tasa_fraude_pct"], color=colors, height=0.55)
    for b, rate, fraudes, n in zip(bars, df["tasa_fraude_pct"], df["fraudes"], df["etiquetadas"]):
        ax1.annotate(f"{rate:.3f}%  ({int(fraudes):,} de {int(n):,})",
                     (b.get_width(), b.get_y() + b.get_height() / 2), xytext=(6, 0),
                     textcoords="offset points", va="center", fontsize=9.5, color=NAVY)
    ax1.set_xlim(0, df["tasa_fraude_pct"].max() * 1.75)
    ax1.set_xlabel("Tasa de fraude sobre transacciones etiquetadas (%)")
    ax1.set_title("Tasa de fraude por canal de pago")
    ax1.legend(handles=[Patch(color=ORANGE, label="Online"), Patch(color=TEAL, label="Presencial")],
               loc="lower right")

    fraud_share = df.sort_values("fraudes", ascending=False)
    ax2.pie(fraud_share["fraudes"], labels=fraud_share["canal_etiqueta"],
            colors=[ORANGE, NAVY, TEAL][: len(fraud_share)],
            autopct=lambda p: f"{p:.1f}%", startangle=110,
            wedgeprops={"width": 0.42, "edgecolor": "white"}, textprops={"fontsize": 9.5})
    ax2.set_title("Distribución de los fraudes por canal")
    ax2.grid(False)
    fig.tight_layout()
    save(fig, "02_fraude_canal.png")


def fig_fraude_mensual() -> None:
    df = load_mart("mart_fraude_mensual").sort_values("periodo")
    df["fecha"] = pd.to_datetime(df["periodo"] + "-01")
    df["tasa_rolling_6m"] = df["tasa_fraude_pct"].rolling(6, min_periods=1).mean()
    fig, ax = plt.subplots(figsize=(12, 4.8))
    ax.bar(df["fecha"], df["fraudes"], width=22, color=NAVY, alpha=0.55, label="Fraudes por mes")
    ax.set_ylabel("Fraudes confirmados")
    ax.set_xlabel("")
    ax2 = ax.twinx()
    ax2.plot(df["fecha"], df["tasa_fraude_pct"], color=SLATE, lw=1.1, alpha=0.7,
             label="Tasa mensual (%)")
    ax2.plot(df["fecha"], df["tasa_rolling_6m"], color=ORANGE, lw=2.8,
             label="Tasa mensual (media móvil 6 meses)")
    ax2.set_ylabel("Tasa de fraude (%)")
    ax2.grid(False)
    ax2.spines["right"].set_visible(True)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper right", ncol=2, fontsize=8.5)
    ax.set_title("Evolución mensual del fraude (2010 - octubre 2019)")
    save(fig, "03_fraude_mensual.png")


def fig_mcc() -> None:
    df = load_mart("mart_fraude_mcc")
    # --- Tasa de fraude (mínimo 4.000 transacciones etiquetadas) ---
    top = df[df["etiquetadas"] >= 4000].sort_values("tasa_fraude_pct", ascending=False).head(12).iloc[::-1]
    fig, ax = plt.subplots(figsize=(11, 6))
    bars = ax.barh(top["categoria"].str.slice(0, 42), top["tasa_fraude_pct"], color=ORANGE, height=0.68)
    for b, rate, fraudes, n in zip(bars, top["tasa_fraude_pct"], top["fraudes"], top["etiquetadas"]):
        ax.annotate(f"{rate:.2f}%  ({int(fraudes):,}/{int(n):,})",
                    (b.get_width(), b.get_y() + b.get_height() / 2), xytext=(5, 0),
                    textcoords="offset points", va="center", fontsize=8.5, color=NAVY)
    ax.set_xlim(0, top["tasa_fraude_pct"].max() * 1.35)
    ax.set_xlabel("Tasa de fraude (%)")
    ax.set_title("Top 12 categorías MCC (MCC) por tasa de fraude\n(mínimo 4.000 transacciones etiquetadas)")
    save(fig, "04_top_mcc_tasa.png")

    # --- Volumen de fraudes ---
    top_vol = df.sort_values("fraudes", ascending=False).head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(11, 5.4))
    bars = ax.barh(top_vol["categoria"].str.slice(0, 42), top_vol["fraudes"], color=NAVY, height=0.65)
    for b, fraudes, rate in zip(bars, top_vol["fraudes"], top_vol["tasa_fraude_pct"]):
        ax.annotate(f"{int(fraudes):,} fraudes  ({rate:.2f}%)",
                    (b.get_width(), b.get_y() + b.get_height() / 2), xytext=(5, 0),
                    textcoords="offset points", va="center", fontsize=8.5, color=NAVY)
    ax.set_xlim(0, top_vol["fraudes"].max() * 1.32)
    ax.set_xlabel("Fraudes confirmados")
    ax.set_title("Top 10 categorías MCC por volumen de fraudes")
    save(fig, "05_top_mcc_fraudes.png")


def fig_monto() -> None:
    df = load_mart("mart_fraude_monto").sort_values("orden")
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    colors = [SLATE if "Negativo" in x else (ORANGE if x in ("500+", "250-500") else NAVY)
              for x in df["rango_monto"]]
    bars = ax.bar(df["rango_monto"], df["tasa_fraude_pct"], color=colors, width=0.65)
    for b, rate, fraudes, n in zip(bars, df["tasa_fraude_pct"], df["fraudes"], df["etiquetadas"]):
        ax.annotate(f"{rate:.2f}%\n({int(fraudes):,})", (b.get_x() + b.get_width() / 2, rate),
                    xytext=(0, 4), textcoords="offset points", ha="center", fontsize=8.5, color=NAVY)
    ax.set_ylim(0, df["tasa_fraude_pct"].max() * 1.28)
    ax.set_xlabel("Rango del monto de la transacción (USD)")
    ax.set_ylabel("Tasa de fraude (%)")
    ax.set_title("Tasa de fraude según el monto de la transacción")
    ax.tick_params(axis="x", rotation=18)
    save(fig, "06_distribucion_monto.png")


def fig_heatmap() -> None:
    df = load_mart("mart_fraude_hora_dia")
    orden_dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    pivot = (
        df.pivot_table(index="dia_nombre", columns="hora", values="tasa_fraude_pct", aggfunc="sum")
        .reindex(orden_dias)
        .reindex(columns=range(24))
    )
    fig, ax = plt.subplots(figsize=(16, 5.6))
    sns.heatmap(pivot, cmap="YlOrRd", annot=True, fmt=".2f", annot_kws={"fontsize": 7.5},
                linewidths=0.4, linecolor="white", cbar_kws={"label": "Tasa de fraude (%)"}, ax=ax)
    ax.set_xlabel("Hora del día")
    ax.set_ylabel("")
    ax.set_title("Tasa de fraude (%) por día de la semana y hora")
    ax.grid(False)
    save(fig, "07_heatmap_hora_dia.png")


def fig_region() -> None:
    df = load_mart("mart_fraude_estado")
    region = (
        df.groupby("region", as_index=False)[["etiquetadas", "fraudes", "monto_fraudulento"]]
        .sum()
        .sort_values("fraudes", ascending=False)
    )
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), gridspec_kw={"width_ratios": [1, 1.45]})

    colores = {
        "Sin estado / no presencial": ORANGE,
        "Internacional": GOLD,
        "EE. UU.": NAVY,
    }
    wedges, _, autotexts = ax1.pie(
        region["fraudes"],
        colors=[colores.get(r, BLUE) for r in region["region"]],
        autopct=lambda p: f"{p:.1f}%", startangle=100,
        wedgeprops={"width": 0.42, "edgecolor": "white"}, pctdistance=0.78,
    )
    for t in autotexts:
        t.set_fontsize(10)
        t.set_fontweight("bold")
        t.set_color("white")
    ax1.legend(
        wedges,
        [f"{r} ({int(f):,})" for r, f in zip(region["region"], region["fraudes"])],
        loc="lower center", bbox_to_anchor=(0.5, -0.18), ncol=2, fontsize=8.5,
    )
    ax1.set_title("¿Dónde ocurren los fraudes?")
    ax1.grid(False)

    top = (
        df[df["region"] != "Sin estado / no presencial"]
        .sort_values("fraudes", ascending=False)
        .head(10)
        .iloc[::-1]
    )
    colors = [GOLD if r == "Internacional" else NAVY for r in top["region"]]
    bars = ax2.barh(top["estado"], top["fraudes"], color=colors, height=0.66)
    for b, f, rate in zip(bars, top["fraudes"], top["tasa_fraude_pct"]):
        ax2.annotate(f"{int(f):,}  ({rate:.2f}%)", (b.get_width(), b.get_y() + b.get_height() / 2),
                     xytext=(5, 0), textcoords="offset points", va="center", fontsize=8.5, color=NAVY)
    ax2.set_xlim(0, top["fraudes"].max() * 1.32)
    ax2.set_xlabel("Fraudes confirmados")
    ax2.set_title("Top 10 estados/países (sin transacciones sin estado)")
    ax2.legend(handles=[Patch(color=NAVY, label="EE. UU."), Patch(color=GOLD, label="Internacional")],
               loc="lower right")
    fig.tight_layout()
    save(fig, "08_fraude_region.png")


def fig_tarjeta_errores() -> None:
    tarj = load_mart("mart_fraude_tarjeta")
    tipo = (
        tarj.groupby("tipo_tarjeta", as_index=False)[["etiquetadas", "fraudes"]]
        .sum()
        .assign(tasa=lambda d: d["fraudes"] / d["etiquetadas"] * 100)
        .sort_values("tasa")
    )
    err = load_mart("mart_fraude_errores")
    principales = [
        "Sin error", "Bad CVV", "Bad Expiration", "Bad Card Number",
        "Bad PIN", "Insufficient Balance", "Technical Glitch",
    ]
    err = err[err["error"].isin(principales)].sort_values("tasa_fraude_pct")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 4.8), gridspec_kw={"width_ratios": [1, 1.35]})
    bars = ax1.barh(tipo["tipo_tarjeta"], tipo["tasa"], color=[TEAL, BLUE, ORANGE], height=0.55)
    for b, row in zip(bars, tipo.itertuples()):
        ax1.annotate(f"{row.tasa:.3f}%  ({int(row.fraudes):,})",
                     (b.get_width(), b.get_y() + b.get_height() / 2), xytext=(5, 0),
                     textcoords="offset points", va="center", fontsize=9, color=NAVY)
    ax1.set_xlim(0, tipo["tasa"].max() * 1.65)
    ax1.set_xlabel("Tasa de fraude (%)")
    ax1.set_title("Tasa de fraude por tipo de tarjeta")

    colors = [NAVY if e == "Sin error" else ORANGE for e in err["error"]]
    bars = ax2.barh(err["error"], err["tasa_fraude_pct"], color=colors, height=0.62)
    for b, rate in zip(bars, err["tasa_fraude_pct"]):
        ax2.annotate(f"{rate:.2f}%", (b.get_width(), b.get_y() + b.get_height() / 2),
                     xytext=(5, 0), textcoords="offset points", va="center", fontsize=9, color=NAVY)
    ax2.set_xlim(0, err["tasa_fraude_pct"].max() * 1.25)
    ax2.set_xlabel("Tasa de fraude (%)")
    ax2.set_title("Tasa de fraude según el error reportado en la transacción")
    fig.tight_layout()
    save(fig, "09_fraude_tarjeta_errores.png")


def build_insights() -> dict:
    """Resume los principales hallazgos en un JSON para documentación y pruebas."""
    kpi = load_mart("mart_kpis").iloc[0].to_dict()
    anual = load_mart("mart_fraude_anual")
    canal = load_mart("mart_fraude_canal")
    mcc = load_mart("mart_fraude_mcc")
    monto = load_mart("mart_fraude_monto")
    estado = load_mart("mart_fraude_estado")
    errores = load_mart("mart_fraude_errores")
    hora = load_mart("mart_fraude_hora_dia")
    tarjeta = load_mart("mart_fraude_tarjeta")
    region = estado.groupby("region", as_index=False)[["etiquetadas", "fraudes"]].sum()
    region["tasa_fraude_pct"] = (region["fraudes"] / region["etiquetadas"] * 100).round(4)

    def clean(d: dict) -> dict:
        out = {}
        for k, v in d.items():
            if isinstance(v, (np.integer,)):
                out[k] = int(v)
            elif isinstance(v, (np.floating, float)):
                out[k] = None if pd.isna(v) else float(round(float(v), 4))
            elif pd.isna(v):
                out[k] = None
            else:
                out[k] = v
        return out

    insights = {
        "kpis": clean(kpi),
        "anual": [clean(r) for r in anual.to_dict(orient="records")],
        "canal": [clean(r) for r in canal.to_dict(orient="records")],
        "top_mcc_tasa": [
            clean(r) for r in mcc[mcc["etiquetadas"] >= 4000]
            .sort_values("tasa_fraude_pct", ascending=False).head(5).to_dict(orient="records")
        ],
        "top_mcc_volumen": [clean(r) for r in mcc.sort_values("fraudes", ascending=False).head(5).to_dict(orient="records")],
        "monto": [clean(r) for r in monto.sort_values("orden").to_dict(orient="records")],
        "region": [clean(r) for r in region.sort_values("fraudes", ascending=False).to_dict(orient="records")],
        "top_estado_pais": [
            clean(r) for r in estado[estado["region"] != "Sin estado / no presencial"]
            .sort_values("fraudes", ascending=False).head(8).to_dict(orient="records")
        ],
        "errores": [clean(r) for r in errores.head(8).to_dict(orient="records")],
        "hora_pico": clean(hora.sort_values("tasa_fraude_pct", ascending=False).iloc[0].to_dict()),
        "hora_valle": clean(hora.sort_values("tasa_fraude_pct", ascending=True).iloc[0].to_dict()),
        "tarjeta_tasa": [
            clean(r) for r in tarjeta.groupby(["marca", "tipo_tarjeta"], as_index=False)[["etiquetadas", "fraudes"]]
            .sum().assign(tasa=lambda d: d["fraudes"] / d["etiquetadas"] * 100)
            .sort_values("tasa", ascending=False).head(5).to_dict(orient="records")
        ],
    }
    out = RESULTADOS_DIR / "hallazgos.json"
    out.write_text(json.dumps(insights, ensure_ascii=False, indent=2), encoding="utf-8")
    log.info("Hallazgos -> %s", out.relative_to(RESULTADOS_DIR.parent.parent.parent))
    return insights


def main() -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    RESULTADOS_DIR.mkdir(parents=True, exist_ok=True)
    fig_fraude_anual()
    fig_fraude_canal()
    fig_fraude_mensual()
    fig_mcc()
    fig_monto()
    fig_heatmap()
    fig_region()
    fig_tarjeta_errores()
    build_insights()
    log.info("Visualizaciones EDA completadas.")


if __name__ == "__main__":
    main()
