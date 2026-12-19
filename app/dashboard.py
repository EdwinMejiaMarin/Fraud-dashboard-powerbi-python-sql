"""Dashboard interactivo de fraude en transacciones con tarjeta (Streamlit).

Ejecutar:
    streamlit run app/dashboard.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import FIGURES_DIR, MARTS_DIR, REPORTS_DIR, TABLES_DIR  # noqa: E402

NAVY = "#0B1F3A"
BLUE = "#0F4C81"
ORANGE = "#E4572E"
TEAL = "#17BEBB"
GOLD = "#FFC914"
SLATE = "#6C757D"
PALETTE = [NAVY, ORANGE, TEAL, GOLD, BLUE, SLATE]

st.set_page_config(
    page_title="Fraude con tarjeta | Dashboard",
    page_icon="💳",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .main .block-container {padding-top: 1.5rem; padding-bottom: 3rem; max-width: 1400px;}
    .hero {background: linear-gradient(120deg, #0B1F3A 0%, #0F4C81 70%, #E4572E 130%);
           padding: 1.4rem 1.8rem; border-radius: 14px; color: white; margin-bottom: 1.2rem;}
    .hero h1 {color: white; font-size: 1.85rem; margin: 0 0 .25rem 0;}
    .hero p {color: #DCE6F2; margin: 0; font-size: .98rem;}
    div[data-testid="stMetric"] {background: #FFFFFF; border: 1px solid #E3E8EF;
           border-radius: 12px; padding: 0.9rem 1rem; box-shadow: 0 1px 3px rgba(11,31,58,.06);}
    div[data-testid="stMetricLabel"] {color: #5A6B7F; font-weight: 600;}
    div[data-testid="stMetricValue"] {color: #0B1F3A;}
    .note-box {background: #F4F7FB; border-left: 4px solid #17BEBB; padding: .8rem 1rem;
               border-radius: 8px; font-size: .92rem; color: #24384F;}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def load_data():
    marts = {
        p.stem: pd.read_csv(p)
        for p in sorted(MARTS_DIR.glob("mart_*.csv"))
    }
    metrics_path = REPORTS_DIR / "metrics_modelo.json"
    metrics = json.loads(metrics_path.read_text(encoding="utf-8")) if metrics_path.exists() else None
    quality_path = TABLES_DIR / "calidad_datos.csv"
    quality = pd.read_csv(quality_path) if quality_path.exists() else None
    return marts, metrics, quality


marts, metrics, quality = load_data()
if "mart_kpis" not in marts:
    st.error("No se encontraron los marts en data/processed/marts. Ejecuta primero: `python -m src.etl`")
    st.stop()

kpi = marts["mart_kpis"].iloc[0]
anual = marts["mart_fraude_anual"]
canal = marts["mart_fraude_canal"]
canal_anual = marts["mart_fraude_canal_anual"]
mensual = marts["mart_fraude_mensual"]
mcc = marts["mart_fraude_mcc"]
estado = marts["mart_fraude_estado"]
hora_dia = marts["mart_fraude_hora_dia"]
monto = marts["mart_fraude_monto"]
tarjeta = marts["mart_fraude_tarjeta"]
errores = marts["mart_fraude_errores"]
clientes = marts["mart_fraude_cliente"]
demografia = marts["mart_fraude_demografia"]


def fmt_int(value) -> str:
    return f"{int(round(value)):,}".replace(",", ".")


def fmt_money(value) -> str:
    return f"${value:,.0f}".replace(",", ".")


def fmt_pct(value, decimals: int = 2) -> str:
    return f"{value:.{decimals}f}%"


def style_fig(fig: go.Figure, height: int = 400, title: str | None = None) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        height=height,
        title=dict(text=title, font=dict(size=15, color=NAVY)) if title else None,
        font=dict(family="Segoe UI, Arial", color=NAVY, size=12),
        margin=dict(l=10, r=10, t=55 if title else 25, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title_text=""),
        hoverlabel=dict(bgcolor="white", font_size=12),
    )
    fig.update_xaxes(gridcolor="#E8EDF3", linecolor="#D9DEE5")
    fig.update_yaxes(gridcolor="#E8EDF3", linecolor="#D9DEE5")
    return fig


def show_fig(fig: go.Figure) -> None:
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
st.sidebar.markdown("### 💳 Navegación")
pagina = st.sidebar.radio(
    "Sección",
    ["Resumen ejecutivo", "Patrones de fraude", "Modelo predictivo", "Datos y metodología"],
    label_visibility="collapsed",
    key="pagina",
)
st.sidebar.markdown("---")
st.sidebar.markdown(
    f"""
    **Dataset**
    - {fmt_int(kpi['total_transacciones'])} transacciones
    - {fmt_int(kpi['transacciones_etiquetadas'])} etiquetadas ({kpi['cobertura_etiquetas_pct']:.1f}%)
    - {fmt_int(kpi['fraudes'])} fraudes confirmados
    - Periodo: 2010-01-01 a 2019-10-31
    """
)
st.sidebar.caption("Dataset sintético con fines educativos y de portafolio. No contiene datos reales de personas.")

st.markdown(
    """
    <div class="hero">
      <h1>Analítica de fraude en transacciones con tarjeta</h1>
      <p>Pipeline end-to-end en Python + SQL + Power BI · 13,3 millones de transacciones (2010–2019) ·
      Detección de patrones, segmentación de riesgo y modelo de machine learning.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Página 1: Resumen ejecutivo
# ---------------------------------------------------------------------------
if pagina == "Resumen ejecutivo":
    st.subheader("Indicadores clave")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Fraudes confirmados", fmt_int(kpi["fraudes"]), f"{kpi['tasa_fraude_pct']:.4f}% de etiquetadas")
    c2.metric("Monto fraudulento", fmt_money(kpi["monto_fraudulento"]), f"{kpi['tasa_fraude_monto_pct']:.2f}% del monto etiquetado")
    c3.metric("Fraudes online", fmt_pct(kpi["pct_fraudes_online"], 1), f"tasa online {kpi['tasa_fraude_online_pct']:.3f}%")
    c4.metric("Ticket promedio fraude", fmt_money(kpi["ticket_promedio_fraude"]), f"vs. {fmt_money(kpi['ticket_promedio_no_fraude'])} no fraude")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Transacciones totales", fmt_int(kpi["total_transacciones"]), "2010 – oct 2019")
    c2.metric("Transacciones etiquetadas", fmt_int(kpi["transacciones_etiquetadas"]), f"cobertura {kpi['cobertura_etiquetas_pct']:.1f}%")
    c3.metric("Clientes activos", fmt_int(kpi["clientes_activos"]), f"{fmt_int(kpi['tarjetas_activas'])} tarjetas")
    c4.metric("Comercios únicos", fmt_int(kpi["comercios_unicos"]), f"tasa presencial {kpi['tasa_fraude_presencial_pct']:.3f}%")

    st.markdown(
        f"""
        <div class="note-box">
        <b>Lectura rápida:</b> solo el 67% de las transacciones tiene etiqueta de fraude (el resto no permite saber si fue fraude).
        Por eso las tasas se calculan sobre <b>transacciones etiquetadas</b>. El fraude es un evento raro
        ({kpi['tasa_fraude_pct']:.4f}% de las etiquetadas), pero se concentra en canales y geografías específicas.
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.write("")

    col1, col2 = st.columns([1.45, 1])
    with col1:
        fig = go.Figure()
        fig.add_bar(x=anual["anio"], y=anual["fraudes"], name="Fraudes", marker_color=NAVY,
                    hovertemplate="Año %{x}<br>Fraudes: %{y:,.0f}<extra></extra>")
        fig.add_scatter(x=anual["anio"], y=anual["tasa_fraude_pct"], name="Tasa de fraude (%)",
                        yaxis="y2", mode="lines+markers", line=dict(color=ORANGE, width=3),
                        marker=dict(size=8), hovertemplate="Año %{x}<br>Tasa: %{y:.4f}%<extra></extra>")
        fig.update_layout(
            yaxis=dict(title="Fraudes confirmados"),
            yaxis2=dict(title="Tasa de fraude (%)", overlaying="y", side="right", showgrid=False),
            xaxis=dict(title="Año", dtick=1),
            hovermode="x unified",
        )
        style_fig(fig, 420, "Fraude por año: volumen vs. tasa")
        show_fig(fig)
        st.caption("2019 incluye información hasta el 31 de octubre. Tasa = fraudes / transacciones etiquetadas.")
    with col2:
        fig = go.Figure(
            go.Pie(
                labels=canal["canal_etiqueta"], values=canal["fraudes"], hole=0.55,
                marker=dict(colors=[ORANGE, NAVY, TEAL]), sort=False,
                textinfo="label+percent", textfont=dict(size=11),
            )
        )
        style_fig(fig, 420, "Distribución de fraudes por canal")
        show_fig(fig)

    col1, col2 = st.columns([1.6, 1])
    with col1:
        m = mensual.sort_values("periodo").copy()
        m["fecha"] = pd.to_datetime(m["periodo"] + "-01")
        m["tasa_mm6"] = m["tasa_fraude_pct"].rolling(6, min_periods=1).mean()
        fig = go.Figure()
        fig.add_bar(x=m["fecha"], y=m["fraudes"], name="Fraudes por mes", marker_color=NAVY, opacity=0.55)
        fig.add_scatter(x=m["fecha"], y=m["tasa_fraude_pct"], name="Tasa mensual", mode="lines",
                        line=dict(color=SLATE, width=1), opacity=0.6)
        fig.add_scatter(x=m["fecha"], y=m["tasa_mm6"], name="Media móvil 6 meses", mode="lines",
                        line=dict(color=ORANGE, width=3))
        fig.update_layout(yaxis=dict(title="Fraudes"), xaxis=dict(title=""), hovermode="x unified")
        style_fig(fig, 360, "Evolución mensual del fraude")
        show_fig(fig)
    with col2:
        fig = px.bar(
            canal.sort_values("tasa_fraude_pct"), x="tasa_fraude_pct", y="canal_etiqueta", orientation="h",
            color="grupo_canal", color_discrete_map={"Online": ORANGE, "Presencial": TEAL},
            text=canal.sort_values("tasa_fraude_pct")["tasa_fraude_pct"].map(lambda v: f"{v:.3f}%"),
            labels={"tasa_fraude_pct": "Tasa de fraude (%)", "canal_etiqueta": "", "grupo_canal": "Grupo"},
            hover_data={"etiquetadas": ":,", "fraudes": ":,"},
        )
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig.update_layout(xaxis=dict(range=[0, canal["tasa_fraude_pct"].max() * 1.45]))
        style_fig(fig, 360, "Tasa de fraude por canal")
        show_fig(fig)

    st.subheader("Ranking de riesgo por región")
    region = (
        estado.groupby("region", as_index=False)[["etiquetadas", "fraudes", "monto_fraudulento"]]
        .sum()
    )
    region["tasa_fraude_pct"] = (region["fraudes"] / region["etiquetadas"] * 100).round(4)
    region = region.sort_values("fraudes", ascending=False)
    col1, col2 = st.columns([1, 1.4])
    with col1:
        fig = px.bar(
            region, x="region", y="fraudes", color="region", color_discrete_sequence=PALETTE,
            text="tasa_fraude_pct", labels={"region": "", "fraudes": "Fraudes"},
            hover_data={"etiquetadas": ":,", "tasa_fraude_pct": ":.3f"},
        )
        fig.update_traces(texttemplate="tasa %{text:.3f}%", textposition="outside", cliponaxis=False)
        fig.update_layout(showlegend=False, yaxis=dict(range=[0, region["fraudes"].max() * 1.25]))
        style_fig(fig, 340, "Fraudes por región")
        show_fig(fig)
    with col2:
        st.dataframe(
            region[["region", "etiquetadas", "fraudes", "tasa_fraude_pct", "monto_fraudulento"]]
            .rename(columns={
                "region": "Región", "etiquetadas": "Etiquetadas", "fraudes": "Fraudes",
                "tasa_fraude_pct": "Tasa fraude (%)", "monto_fraudulento": "Monto fraudulento (USD)",
            }),
            hide_index=True, width="stretch",
        )
        st.caption("“Sin estado / no presencial” agrupa transacciones sin estado del comercio (mayormente online).")

# ---------------------------------------------------------------------------
# Página 2: Patrones de fraude
# ---------------------------------------------------------------------------
elif pagina == "Patrones de fraude":
    st.subheader("¿Cuándo, dónde y cómo ocurre el fraude?")
    orden_dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    pivot = (
        hora_dia.pivot_table(index="dia_nombre", columns="hora", values="tasa_fraude_pct", aggfunc="sum")
        .reindex(orden_dias).reindex(columns=range(24))
    )
    fig = go.Figure(
        go.Heatmap(
            z=pivot.values, x=[f"{h:02d}:00" for h in pivot.columns], y=pivot.index,
            colorscale="YlOrRd", colorbar=dict(title="Tasa (%)"),
            hovertemplate="%{y} %{x}<br>Tasa: %{z:.3f}%<extra></extra>",
        )
    )
    fig.update_yaxes(autorange="reversed")
    style_fig(fig, 390, "Tasa de fraude (%) por día de la semana y hora")
    show_fig(fig)
    st.caption(
        f"Hora pico: {hora_dia.loc[hora_dia['tasa_fraude_pct'].idxmax(), 'dia_nombre']} a las "
        f"{int(hora_dia.loc[hora_dia['tasa_fraude_pct'].idxmax(), 'hora']):02d}:00 "
        f"({hora_dia['tasa_fraude_pct'].max():.2f}%). Las transacciones nocturnas (20:00–02:00) concentran menor tasa."
    )

    col1, col2 = st.columns(2)
    with col1:
        opcion = st.radio("Ordenar categorías MCC por:", ["Tasa de fraude (mín. 4.000 etiq.)", "Volumen de fraudes"],
                          horizontal=True, label_visibility="collapsed")
        if opcion.startswith("Tasa"):
            data = mcc[mcc["etiquetadas"] >= 4000].sort_values("tasa_fraude_pct", ascending=False).head(12)
            xcol, xlab, title = "tasa_fraude_pct", "Tasa de fraude (%)", "Top MCC por tasa de fraude"
            text = data["tasa_fraude_pct"].map(lambda v: f"{v:.2f}%")
        else:
            data = mcc.sort_values("fraudes", ascending=False).head(12)
            xcol, xlab, title = "fraudes", "Fraudes confirmados", "Top MCC por volumen de fraudes"
            text = data["fraudes"].map(lambda v: f"{int(v):,}")
        d = data.sort_values(xcol)
        fig = px.bar(d, x=xcol, y="categoria", orientation="h", text=text, color=xcol,
                     color_continuous_scale=["#0B1F3A", "#0F4C81", "#E4572E"],
                     labels={xcol: xlab, "categoria": ""},
                     hover_data={"etiquetadas": ":,", "fraudes": ":,", "tasa_fraude_pct": ":.3f"})
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig.update_layout(coloraxis_showscale=False, xaxis=dict(range=[0, d[xcol].max() * 1.32]))
        style_fig(fig, 470, title)
        show_fig(fig)
    with col2:
        m = monto.sort_values("orden")
        fig = px.bar(m, x="rango_monto", y="tasa_fraude_pct", text=m["tasa_fraude_pct"].map(lambda v: f"{v:.2f}%"),
                     color="tasa_fraude_pct", color_continuous_scale=["#0B1F3A", "#0F4C81", "#E4572E"],
                     labels={"rango_monto": "Rango de monto (USD)", "tasa_fraude_pct": "Tasa de fraude (%)"},
                     hover_data={"etiquetadas": ":,", "fraudes": ":,"})
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig.update_layout(coloraxis_showscale=False, yaxis=dict(range=[0, m["tasa_fraude_pct"].max() * 1.28]))
        style_fig(fig, 470, "Tasa de fraude por rango de monto")
        show_fig(fig)

    col1, col2 = st.columns(2)
    with col1:
        tipo = (tarjeta.groupby("tipo_tarjeta", as_index=False)[["etiquetadas", "fraudes"]].sum())
        tipo["tasa_fraude_pct"] = (tipo["fraudes"] / tipo["etiquetadas"] * 100).round(4)
        tipo = tipo.sort_values("tasa_fraude_pct")
        fig = px.bar(tipo, x="tasa_fraude_pct", y="tipo_tarjeta", orientation="h",
                     text=tipo["tasa_fraude_pct"].map(lambda v: f"{v:.3f}%"),
                     color="tipo_tarjeta", color_discrete_sequence=[TEAL, BLUE, ORANGE],
                     labels={"tasa_fraude_pct": "Tasa de fraude (%)", "tipo_tarjeta": ""},
                     hover_data={"etiquetadas": ":,", "fraudes": ":,"})
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig.update_layout(showlegend=False, xaxis=dict(range=[0, tipo["tasa_fraude_pct"].max() * 1.4]))
        style_fig(fig, 360, "Tasa de fraude por tipo de tarjeta")
        show_fig(fig)
    with col2:
        principales = ["Sin error", "Bad CVV", "Bad Expiration", "Bad Card Number", "Bad PIN",
                       "Insufficient Balance", "Technical Glitch"]
        e = errores[errores["error"].isin(principales)].sort_values("tasa_fraude_pct")
        fig = px.bar(e, x="tasa_fraude_pct", y="error", orientation="h",
                     text=e["tasa_fraude_pct"].map(lambda v: f"{v:.2f}%"),
                     color="tasa_fraude_pct", color_continuous_scale=["#0B1F3A", "#E4572E"],
                     labels={"tasa_fraude_pct": "Tasa de fraude (%)", "error": ""},
                     hover_data={"etiquetadas": ":,", "fraudes": ":,"})
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig.update_layout(coloraxis_showscale=False, xaxis=dict(range=[0, e["tasa_fraude_pct"].max() * 1.32]))
        style_fig(fig, 360, "Tasa de fraude según error reportado")
        show_fig(fig)

    st.subheader("Estados y países con más fraudes")
    top_estado = estado.sort_values("fraudes", ascending=False).head(15)
    fig = px.bar(
        top_estado, x="estado", y="fraudes", color="region",
        color_discrete_map={"EE. UU.": NAVY, "Internacional": GOLD, "Sin estado / no presencial": ORANGE},
        labels={"estado": "", "fraudes": "Fraudes", "region": "Región"},
        hover_data={"etiquetadas": ":,", "tasa_fraude_pct": ":.3f"},
    )
    fig.update_layout(xaxis=dict(tickangle=-30))
    style_fig(fig, 390, "Top 15 estados/países por fraudes confirmados")
    show_fig(fig)
    st.dataframe(
        top_estado[["estado", "region", "etiquetadas", "fraudes", "tasa_fraude_pct", "monto_fraudulento"]]
        .rename(columns={
            "estado": "Estado / país", "region": "Región", "etiquetadas": "Etiquetadas",
            "fraudes": "Fraudes", "tasa_fraude_pct": "Tasa fraude (%)", "monto_fraudulento": "Monto fraudulento (USD)",
        }),
        hide_index=True, width="stretch",
    )

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Tasa de fraude por sexo y grupo de edad**")
        fig = px.bar(demografia, x="grupo_edad", y="tasa_fraude_pct", color="genero", barmode="group",
                     color_discrete_sequence=[NAVY, ORANGE],
                     labels={"grupo_edad": "Grupo de edad", "tasa_fraude_pct": "Tasa de fraude (%)", "genero": "Género"})
        style_fig(fig, 330)
        show_fig(fig)
    with col2:
        st.markdown("**Top 10 clientes con más fraudes**")
        top_cli = clientes.sort_values(["fraudes", "monto_fraudulento"], ascending=False).head(10)
        st.dataframe(
            top_cli[["client_id", "edad", "genero", "puntaje_credito", "etiquetadas", "fraudes", "tasa_fraude_pct"]]
            .rename(columns={
                "client_id": "Cliente", "edad": "Edad", "genero": "Género", "puntaje_credito": "Score",
                "etiquetadas": "Etiquetadas", "fraudes": "Fraudes", "tasa_fraude_pct": "Tasa (%)",
            }),
            hide_index=True, width="stretch", height=330,
        )

# ---------------------------------------------------------------------------
# Página 3: Modelo predictivo
# ---------------------------------------------------------------------------
elif pagina == "Modelo predictivo":
    st.subheader("Modelo de detección de fraude")
    if metrics is None:
        st.warning("Aún no hay métricas del modelo. Ejecuta `python -m src.model` para entrenarlo.")
        st.stop()

    display = {"Regresion Logistica": "Regresión Logística", "HistGradientBoosting": "HistGradientBoosting"}
    mejor_k = metrics["mejor_modelo"]
    otro_k = "HistGradientBoosting" if mejor_k == "Regresion Logistica" else "Regresion Logistica"
    mejor = metrics["modelos"][mejor_k]
    otro = metrics["modelos"][otro_k]
    thr = metrics["umbral_recomendado"]
    test_f1 = mejor["test_umbral_f1"]

    st.markdown(
        f"""
        <div class="note-box">
        <b>Split temporal:</b> entrenamiento con transacciones de 2010–2017
        ({fmt_int(metrics['datos']['train']['filas'])} filas: todos los fraudes + 600.000 no fraude muestreados),
        validación con 2018 completo ({fmt_int(metrics['datos']['validacion']['filas'])} filas) para elegir modelo y umbral,
        y test con 2019 completo ({fmt_int(metrics['datos']['test']['filas'])} filas) para la evaluación final.
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.write("")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("PR-AUC (test)", f"{mejor['pr_auc_test']:.3f}", f"baseline {metrics['datos']['prevalencia_test_pct']:.3f}%")
    c2.metric("ROC-AUC (test)", f"{mejor['roc_auc_test']:.3f}", f"{display[otro_k]}: {otro['roc_auc_test']:.3f}")
    c3.metric("Recall @ umbral", f"{test_f1['recall']*100:.1f}%", f"umbral {thr:.4f}")
    c4.metric("Precisión @ umbral", f"{test_f1['precision']*100:.1f}%", f"F1 {test_f1['f1']:.3f}")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Fraudes detectados", f"{test_f1['tp']:,}".replace(",", "."), f"de {metrics['datos']['test']['fraudes']:,}".replace(",", "."))
    c2.metric("Falsas alarmas", f"{test_f1['fp']:,}".replace(",", "."), f"{test_f1['tasa_alerta_pct']:.2f}% de alertas")
    c3.metric("Fraudes no detectados", f"{test_f1['fn']:,}".replace(",", "."), "falsos negativos")
    c4.metric("Alertas totales", f"{test_f1['alertas']:,}".replace(",", "."), "revisión manual")

    st.info(
        f"**Modelo seleccionado:** {display[mejor_k]} (PR-AUC de validación 2018 = {mejor['pr_auc_validacion']:.3f}, "
        f"vs. {otro['pr_auc_validacion']:.3f} de {display[otro_k]}). La selección se hizo solo con validación; "
        "el test 2019 se reservó para la medición final."
    )

    st.subheader("Comparación de modelos")
    comp = pd.DataFrame([
        {
            "Modelo": display[name],
            "PR-AUC val.": res["pr_auc_validacion"], "ROC-AUC val.": res["roc_auc_validacion"],
            "PR-AUC test": res["pr_auc_test"], "ROC-AUC test": res["roc_auc_test"],
            "Recall @ F1 (test)": res["test_umbral_f1"]["recall"],
            "Precisión @ F1 (test)": res["test_umbral_f1"]["precision"],
            "F1 (test)": res["test_umbral_f1"]["f1"],
            "Umbral F1 (val.)": res["umbral_f1_validacion"],
        }
        for name, res in metrics["modelos"].items()
    ])
    st.dataframe(comp, hide_index=True, width="stretch")
    st.caption("Métricas de test sobre 2019 completo. El umbral se seleccionó maximizando F1 en validación (2018), nunca en test.")

    col1, col2 = st.columns(2)
    with col1:
        p = FIGURES_DIR / "10_curva_pr.png"
        if p.exists():
            st.image(str(p), caption="Curva Precisión-Recall (test 2019)", width="stretch")
    with col2:
        p = FIGURES_DIR / "11_curva_roc.png"
        if p.exists():
            st.image(str(p), caption="Curva ROC (test 2019)", width="stretch")

    col1, col2 = st.columns(2)
    with col1:
        p = FIGURES_DIR / "12_matriz_confusion.png"
        if p.exists():
            st.image(str(p), caption=f"Matriz de confusión con umbral {thr:.3f}", width="stretch")
    with col2:
        p = FIGURES_DIR / "14_umbral_precision_recall.png"
        if p.exists():
            st.image(str(p), caption="Selección de umbral en validación (2018)", width="stretch")

    st.subheader("Importancia de variables")
    imp = pd.DataFrame(metrics["importancia_variables"]).sort_values("importancia_media", ascending=True).tail(15)
    fig = px.bar(
        imp, x="importancia_media", y="variable", orientation="h", error_x="importancia_std",
        color="importancia_media", color_continuous_scale=["#0F4C81", "#E4572E"],
        labels={"importancia_media": "Caída media de PR-AUC al permutar", "variable": ""},
    )
    fig.update_layout(coloraxis_showscale=False)
    style_fig(fig, 480, "Importancia por permutación (HistGradientBoosting)")
    show_fig(fig)
    st.caption(
        "La importancia mide cuánto cae el PR-AUC al permutar aleatoriamente cada variable en una muestra del test. "
        "El estado/país del comercio y la categoría MCC concentran la mayor caída; canal y monto quedan correlacionados con ellos."
    )

    st.subheader("Umbrales de decisión en test")
    umbrales = pd.DataFrame([
        {
            "Modelo": display[name],
            "Escenario": escenario,
            **res[key],
        }
        for name, res in metrics["modelos"].items()
        for escenario, key in (
            ("Umbral 0.5", "test_umbral_0_5"),
            ("Umbral F1 (val.)", "test_umbral_f1"),
            ("Umbral recall ≥ 80% (val.)", "test_umbral_recall80"),
        )
    ])
    st.dataframe(
        umbrales[["Modelo", "Escenario", "umbral", "precision", "recall", "f1", "tp", "fp", "fn", "alertas", "tasa_alerta_pct"]]
        .rename(columns={
            "umbral": "Umbral", "precision": "Precisión", "recall": "Recall", "f1": "F1",
            "tp": "TP", "fp": "FP", "fn": "FN", "alertas": "Alertas", "tasa_alerta_pct": "Tasa alerta (%)",
        }),
        hide_index=True, width="stretch", height=250,
    )
    st.warning(
        "Las probabilidades del modelo están desbalanceadas con class_weight='balanced' y no están calibradas. "
        "Para producción se recomienda calibrar (isotónica/Platt), monitorear drift y definir el umbral según el costo de "
        "cada falso positivo vs. cada fraude no detectado."
    )

# ---------------------------------------------------------------------------
# Página 4: Datos y metodología
# ---------------------------------------------------------------------------
else:
    st.subheader("Datos, calidad y metodología")
    st.markdown(
        f"""
        **Dataset:** transacciones sintéticas de tarjetas de crédito/débito (2010-01-01 a 2019-10-31) con
        tablas de usuarios, tarjetas, comercios (MCC) y etiquetas de fraude.

        - **Transacciones totales:** {fmt_int(kpi['total_transacciones'])}
        - **Etiquetadas:** {fmt_int(kpi['transacciones_etiquetadas'])} ({kpi['cobertura_etiquetas_pct']:.2f}%) — el resto no tiene etiqueta y no entra en las tasas de fraude.
        - **Fraudes:** {fmt_int(kpi['fraudes'])} ({kpi['tasa_fraude_pct']:.4f}% de las etiquetadas).
        - **Clientes / tarjetas / comercios:** {fmt_int(kpi['clientes_activos'])} / {fmt_int(kpi['tarjetas_activas'])} / {fmt_int(kpi['comercios_unicos'])}.
        - **Campos sensibles:** `card_number` y `cvv` se excluyeron del repositorio y de los marts.
        """
    )
    if quality is not None:
        st.markdown("**Chequeos de calidad**")
        st.dataframe(quality.rename(columns={"indicador": "Indicador", "valor": "Valor"}),
                     hide_index=True, width="stretch")
    st.markdown(
        """
        **Decisiones metodológicas**
        1. **Tasas sobre etiquetadas:** como solo el 67% de las transacciones tiene etiqueta, el denominador de las tasas es
           el número de transacciones etiquetadas (no el total). Los volúmenes y montos totales sí usan todas las transacciones.
        2. **Montos negativos:** existen devoluciones/ajustes (aprox. 3,3% de las transacciones). Se conservan porque pueden
           ser parte del patrón de fraude; el ticket promedio de fraude incluye esos valores.
        3. **Geografía:** `merchant_state` contiene códigos de EE. UU., nombres de países en transacciones internacionales
           y vacíos en transacciones no presenciales. Se clasificó en tres regiones para el análisis.
        4. **Split temporal:** el modelo se entrena con 2010–2017, se calibra el umbral con 2018 y se evalúa con 2019.
           Esto evita fuga de información y refleja el uso real (predecir el futuro).
        5. **Desbalanceo:** 13.332 fraudes en 8,9 millones de etiquetas (0,15%). Se usa `class_weight='balanced'` y se
           priorizan PR-AUC, recall y precisión sobre accuracy.
        6. **Datos sintéticos:** los patrones extremos (p. ej. Italia/Haití, fraude online en ciertos años) son propios del
           dataset y sirven para demostrar el análisis; no deben interpretarse como evidencia del mundo real.
        """
    )
    st.markdown("**Limitaciones**")
    st.markdown(
        """
        - Las etiquetas faltantes (33%) impiden medir el fraude sobre esas transacciones; si el mecanismo de etiquetado no es
          aleatorio, las tasas podrían estar sesgadas.
        - El drift temporal es fuerte (la tasa y el canal dominante cambian por año): un modelo entrenado con años previos
          requiere reentrenamiento y monitoreo continuos.
        - El dataset no incluye variables transaccionales secuenciales (velocidad, historial reciente) que son clave en
          sistemas reales de detección.
        - El modelo es explicativo/predictivo a nivel de transacción, no una decisión automática de bloqueo.
        """
    )
    st.caption("Documentación completa en docs/ · Notebooks en notebooks/ · Consultas SQL en sql/")
