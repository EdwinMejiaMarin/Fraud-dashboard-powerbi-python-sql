"""Genera un mockup estilizado del tablero de fraude (vista previa para README y portafolio).

No es una captura de Power BI: es una composición con matplotlib que usa los mismos marts que el
dashboard de Streamlit y el modelo estrella de Power BI.

Uso:
    python -m src.dashboard_preview
"""
from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Rectangle

from src.config import FIGURES_DIR, MARTS_DIR, REPORTS_DIR

NAVY, BLUE, ORANGE, TEAL, GOLD, SLATE = "#0B1F3A", "#0F4C81", "#E4572E", "#17BEBB", "#FFC914", "#6C757D"
BG, CARD, GRID, MUTED = "#EEF2F7", "#FFFFFF", "#E4EAF1", "#5A6B7F"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "axes.edgecolor": GRID,
        "axes.labelcolor": NAVY,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "text.color": NAVY,
        "axes.titlecolor": NAVY,
    }
)


def _num(v: float) -> str:
    return f"{int(round(v)):,}".replace(",", ".")


def _card(fig, x, y, w, h, title, value, sub, accent=TEAL):
    fig.patches.append(
        FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.012",
            transform=fig.transFigure, facecolor=CARD, edgecolor="#DCE4EE", linewidth=1.0, zorder=1,
        )
    )
    fig.patches.append(
        Rectangle((x + 0.008, y + 0.018), 0.006, h - 0.036, transform=fig.transFigure,
                  facecolor=accent, edgecolor="none", zorder=2)
    )
    fig.text(x + 0.022, y + h - 0.022, title.upper(), fontsize=8.5, color=MUTED, fontweight="bold", va="top")
    fig.text(x + 0.022, y + h * 0.42, value, fontsize=21, color=NAVY, fontweight="bold", va="center")
    fig.text(x + 0.022, y + 0.014, sub, fontsize=8.3, color=MUTED, va="bottom")


def _panel(fig, x, y, w, h, title, subtitle=None):
    fig.patches.append(
        FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.012",
            transform=fig.transFigure, facecolor=CARD, edgecolor="#DCE4EE", linewidth=1.0, zorder=-1,
        )
    )
    fig.text(x + 0.016, y + h - 0.018, title, fontsize=11.5, fontweight="bold", color=NAVY, va="top")
    if subtitle:
        fig.text(x + 0.016, y + h - 0.044, subtitle, fontsize=8.3, color=MUTED, va="top")


def _clean_axes(ax, keep=("left", "bottom")):
    for side, spine in ax.spines.items():
        spine.set_visible(side in keep)


def main() -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    kpi = pd.read_csv(MARTS_DIR / "mart_kpis.csv").iloc[0]
    anual = pd.read_csv(MARTS_DIR / "mart_fraude_anual.csv")
    canal = pd.read_csv(MARTS_DIR / "mart_fraude_canal.csv")
    mcc = pd.read_csv(MARTS_DIR / "mart_fraude_mcc.csv")
    estado = pd.read_csv(MARTS_DIR / "mart_fraude_estado.csv")
    hora_dia = pd.read_csv(MARTS_DIR / "mart_fraude_hora_dia.csv")

    metrics_path = REPORTS_DIR / "metrics_modelo.json"
    metrics = json.loads(metrics_path.read_text(encoding="utf-8")) if metrics_path.exists() else None

    fig = plt.figure(figsize=(16, 10), dpi=135, facecolor=BG, layout=None)
    fig.patches.append(Rectangle((0, 0), 1, 1, transform=fig.transFigure, facecolor=BG, zorder=-20))

    # --- Header ---
    fig.patches.append(Rectangle((0, 0.885), 1, 0.115, transform=fig.transFigure, facecolor=NAVY, zorder=-5))
    fig.patches.append(Rectangle((0, 0.885), 0.36, 0.008, transform=fig.transFigure, facecolor=ORANGE, zorder=-4))
    fig.text(0.025, 0.965, "ANALÍTICA DE FRAUDE EN TRANSACCIONES CON TARJETA", fontsize=19, color="white",
             fontweight="bold", va="top")
    fig.text(0.025, 0.918,
             "13.305.915 transacciones · 2010-01-01 a 2019-10-31 · 8.914.963 etiquetadas (67,0%) · "
             "dataset sintético con fines educativos",
             fontsize=9.5, color="#C9D8EA", va="top")
    fig.text(0.975, 0.955, "Pipeline Python + SQL Server + Power BI", fontsize=10.5, color="white",
             fontweight="bold", ha="right", va="top")
    fig.text(0.975, 0.922, "Vista previa estilizada (datos reales del dataset)", fontsize=8.3, color="#C9D8EA",
             ha="right", va="top")

    # --- KPI cards ---
    ky, kh, kw, gap, kx0 = 0.735, 0.125, 0.2275, 0.014, 0.025
    cards = [
        ("Fraudes confirmados", _num(kpi["fraudes"]),
         f"{kpi['tasa_fraude_pct']:.4f}% de transacciones etiquetadas", ORANGE),
        ("Monto fraudulento", f"${kpi['monto_fraudulento']/1e6:.2f}M",
         f"{kpi['tasa_fraude_monto_pct']:.2f}% del monto etiquetado", NAVY),
        ("Fraudes online", f"{kpi['pct_fraudes_online']:.2f}%",
         f"tasa online {kpi['tasa_fraude_online_pct']:.3f}% vs {kpi['tasa_fraude_presencial_pct']:.3f}% presencial", TEAL),
        ("Ticket promedio de fraude", f"${kpi['ticket_promedio_fraude']:.2f}",
         f"vs. ${kpi['ticket_promedio_no_fraude']:.2f} en no fraude (2,6x)", GOLD),
    ]
    for i, (t, v, s, c) in enumerate(cards):
        _card(fig, kx0 + i * (kw + gap), ky, kw, kh, t, v, s, accent=c)

    # --- Row 2: anual | canal donut | mcc ---
    ry, rh = 0.50, 0.22
    w1, w2, w3 = 0.405, 0.205, 0.305
    x1 = 0.025
    x2 = x1 + w1 + gap
    x3 = x2 + w2 + gap

    _panel(fig, x1, ry, w1, rh, "Fraude por año: volumen vs. tasa",
           "2019 incluye hasta el 31 de octubre. Tasa = fraudes / etiquetadas.")
    ax = fig.add_axes([x1 + 0.04, ry + 0.05, w1 - 0.07, rh - 0.115])
    ax.set_facecolor("none")
    ax.bar(anual["anio"], anual["fraudes"], color=NAVY, width=0.68, zorder=2)
    ax.set_ylabel("Fraudes", fontsize=8)
    ax.tick_params(labelsize=8)
    ax.set_xticks(anual["anio"])
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    _clean_axes(ax, keep=("left", "bottom"))
    ax2 = ax.twinx()
    ax2.plot(anual["anio"], anual["tasa_fraude_pct"], color=ORANGE, marker="o", markersize=4.5, linewidth=2.4, zorder=3)
    ax2.set_ylabel("Tasa (%)", fontsize=8, color=ORANGE)
    ax2.tick_params(labelsize=8, colors=ORANGE)
    ax2.set_ylim(0, anual["tasa_fraude_pct"].max() * 1.25)
    _clean_axes(ax2, keep=("right",))
    ax2.spines["right"].set_color(ORANGE)

    _panel(fig, x2, ry, w2, rh, "Fraudes por canal", "Participación sobre fraudes confirmados")
    axd = fig.add_axes([x2 + 0.008, ry + 0.012, w2 - 0.016, rh - 0.075])
    axd.set_facecolor("none")
    colores = {"Online": ORANGE, "Presencial - Chip": NAVY, "Presencial - Banda": TEAL}
    c = canal.sort_values("fraudes", ascending=False).reset_index(drop=True)
    total_fraudes = float(c["fraudes"].sum())
    axd.pie(
        c["fraudes"], colors=[colores.get(x, SLATE) for x in c["canal_etiqueta"]],
        startangle=90, counterclock=False, radius=0.78, center=(-0.62, 0.0),
        wedgeprops=dict(width=0.32, edgecolor="white", linewidth=1.2),
    )
    axd.text(-0.62, 0.07, _num(total_fraudes), ha="center", va="center", fontsize=11.5, fontweight="bold", color=NAVY)
    axd.text(-0.62, -0.16, "fraudes", ha="center", va="center", fontsize=7, color=MUTED)
    axd.set_xlim(-1.55, 1.65)
    axd.set_ylim(-1.05, 1.05)
    for i, row in c.iterrows():
        yy = 0.36 - i * 0.36
        col = colores.get(row["canal_etiqueta"], SLATE)
        axd.text(0.18, yy, "●", color=col, fontsize=11, va="center", ha="left")
        axd.text(0.34, yy + 0.06, row["canal_etiqueta"], fontsize=7.6, fontweight="bold", color=NAVY, va="center")
        axd.text(0.34, yy - 0.13, f"{row['fraudes']/total_fraudes*100:.1f}% · tasa {row['tasa_fraude_pct']:.3f}%",
                 fontsize=6.9, color=MUTED, va="center")

    _panel(fig, x3, ry, w3, rh, "Top categorías MCC por fraudes",
           "Departamentos y mayoristas lideran el volumen")
    top_mcc = mcc.sort_values("fraudes", ascending=False).head(9).iloc[::-1]
    axm = fig.add_axes([x3 + 0.14, ry + 0.04, w3 - 0.21, rh - 0.115])
    axm.set_facecolor("none")
    etiquetas = [t if len(t) <= 27 else t[:25] + "…" for t in top_mcc["categoria"]]
    axm.barh(etiquetas, top_mcc["fraudes"],
             color=[ORANGE if i == len(top_mcc) - 1 else NAVY for i in range(len(top_mcc))],
             height=0.68, zorder=2)
    axm.tick_params(axis="y", labelsize=7.2, colors=NAVY)
    axm.tick_params(axis="x", labelsize=7)
    axm.set_xlim(0, top_mcc["fraudes"].max() * 1.26)
    for yy, (v, t) in enumerate(zip(top_mcc["fraudes"], top_mcc["tasa_fraude_pct"])):
        axm.text(v + top_mcc["fraudes"].max() * 0.025, yy, f"{_num(v)} · {t:.2f}%", va="center", fontsize=7, color=MUTED)
    axm.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    _clean_axes(axm, keep=("left", "bottom"))

    # --- Row 3: heatmap | region | modelo ---
    ry2, rh2 = 0.055, 0.415
    ww = (1 - 2 * kx0 - 2 * gap) / 3
    rx1, rx2, rx3 = kx0, kx0 + ww + gap, kx0 + 2 * (ww + gap)

    _panel(fig, rx1, ry2, ww, rh2, "Tasa de fraude por día y hora",
           "Pico: domingo 10:00 (0,436%) · madrugada casi sin fraude")
    orden = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    piv = hora_dia.pivot_table(index="dia_nombre", columns="hora", values="tasa_fraude_pct", aggfunc="sum") \
        .reindex(orden).reindex(columns=range(24))
    axh = fig.add_axes([rx1 + 0.06, ry2 + 0.075, ww - 0.085, rh2 - 0.155])
    axh.set_facecolor("none")
    im = axh.imshow(piv.values, aspect="auto", cmap="YlOrRd")
    axh.set_yticks(range(len(orden)))
    axh.set_yticklabels([o[:3] for o in orden], fontsize=7.6, color=NAVY)
    axh.set_xticks(range(0, 24, 2))
    axh.set_xticklabels([f"{h:02d}" for h in range(0, 24, 2)], fontsize=7.2)
    axh.set_xlabel("Hora del día", fontsize=7.8)
    _clean_axes(axh, keep=())
    cb = fig.colorbar(im, ax=axh, fraction=0.032, pad=0.02)
    cb.ax.tick_params(labelsize=6.8)
    cb.outline.set_visible(False)

    _panel(fig, rx2, ry2, ww, rh2, "Tasa de fraude por región",
           "Riesgo fuera de EE. UU. y no presencial")
    reg = estado.groupby("region", as_index=False)[["etiquetadas", "fraudes"]].sum()
    reg["tasa"] = reg["fraudes"] / reg["etiquetadas"] * 100
    reg = reg.sort_values("tasa", ascending=True).reset_index(drop=True)
    map_reg = {"EE. UU.": "EE. UU.", "Sin estado / no presencial": "Sin estado /\nno presencial",
               "Internacional": "Internacional"}
    etiq = [map_reg.get(r, r) for r in reg["region"]]
    axr = fig.add_axes([rx2 + 0.115, ry2 + 0.13, ww - 0.175, rh2 - 0.27])
    axr.set_facecolor("none")
    col_region = {"Sin estado / no presencial": ORANGE, "Internacional": GOLD, "EE. UU.": TEAL}
    axr.barh(range(len(reg)), reg["tasa"], color=[col_region[r] for r in reg["region"]], height=0.5, zorder=2)
    axr.set_yticks(range(len(reg)))
    axr.set_yticklabels(etiq, fontsize=8.2, color=NAVY)
    axr.set_xlim(0, reg["tasa"].max() * 1.7)
    axr.tick_params(axis="x", labelsize=7.2)
    for i, (t, n) in enumerate(zip(reg["tasa"], reg["fraudes"])):
        axr.text(t + reg["tasa"].max() * 0.035, i, f"{t:.3f}%\n{_num(n)} fraudes", va="center", fontsize=7.6,
                 color=MUTED, linespacing=1.25)
    axr.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    _clean_axes(axr, keep=("left", "bottom"))

    _panel(fig, rx3, ry2, ww, rh2, "Modelo de detección",
           "Train 2010-17 · validación 2018 · test 2019")
    axmod = fig.add_axes([rx3 + 0.012, ry2 + 0.02, ww - 0.024, rh2 - 0.085])
    axmod.axis("off")
    if metrics:
        mejor_k = metrics["mejor_modelo"]
        nombre = {"Regresion Logistica": "Regresión Logística", "HistGradientBoosting": "HistGradientBoosting"}[mejor_k]
        m = metrics["modelos"][mejor_k]
        tf1 = m["test_umbral_f1"]
        miles = lambda n: f"{int(n):,}".replace(",", ".")  # noqa: E731
        filas = [
            ("Modelo seleccionado", nombre),
            ("PR-AUC (test)", f"{m['pr_auc_test']:.3f}   ·   ROC-AUC: {m['roc_auc_test']:.3f}"),
            ("Umbral (F1 en validación)", f"{m['umbral_f1_validacion']:.4f}"),
            ("Recall / Precisión / F1", f"{tf1['recall']*100:.1f}%  /  {tf1['precision']*100:.1f}%  /  {tf1['f1']:.3f}"),
            ("Detecciones / alertas",
             f"{miles(tf1['tp'])} de {miles(tf1['tp']+tf1['fn'])} fraudes · {miles(tf1['alertas'])} alertas "
             f"({tf1['tasa_alerta_pct']:.2f}%)"),
        ]
        for i, (k, v) in enumerate(filas):
            yy = 0.95 - i * 0.175
            axmod.text(0.02, yy, k.upper(), fontsize=7.4, color=MUTED, fontweight="bold", va="top")
            axmod.text(0.02, yy - 0.058, v, fontsize=9.6, color=NAVY, va="top",
                       fontweight="bold" if i in (0, 3) else "normal")
        axmod.text(0.02, 0.01, "Selección por PR-AUC de validación; baseline aleatorio = 0,17%.",
                   fontsize=7.2, color=MUTED, va="bottom", style="italic")
    else:
        axmod.text(0.02, 0.6, "Ejecuta `python -m src.model` para generar las métricas.", fontsize=9, color=MUTED)

    fig.text(0.025, 0.014,
             "Fuente: dataset sintético de fraude (Kaggle) · 13,3M transacciones · Tasas sobre transacciones etiquetadas · "
             "Vista previa generada con matplotlib a partir de los marts del proyecto.",
             fontsize=7.6, color=MUTED)

    out = FIGURES_DIR / "dashboard_preview.png"
    fig.savefig(out, dpi=135, facecolor=BG, bbox_inches=None)
    plt.close(fig)
    print(f"Vista previa -> {out}")


if __name__ == "__main__":
    main()
