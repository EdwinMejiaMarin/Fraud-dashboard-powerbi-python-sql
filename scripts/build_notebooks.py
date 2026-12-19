"""Construye y ejecuta los notebooks de análisis y modelado con salidas embebidas.

Uso:
    python scripts/build_notebooks.py

Requiere que `python -m src.etl`, `python -m src.analytics` y `python -m src.model`
se hayan ejecutado antes (los notebooks consumen marts, figuras y métricas).
"""
from __future__ import annotations

import os
from pathlib import Path

import nbformat as nbf
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
NB_DIR = ROOT / "notebooks"
NB_DIR.mkdir(exist_ok=True)


def md(text: str):
    return nbf.v4.new_markdown_cell(text.strip())


def code(src: str):
    return nbf.v4.new_code_cell(src.strip())


SETUP = """
from pathlib import Path
import json
import pandas as pd
from IPython.display import Image, display

ROOT = Path.cwd()
while not (ROOT / "data" / "processed" / "marts").exists() and ROOT != ROOT.parent:
    ROOT = ROOT.parent
MARTS = ROOT / "data" / "processed" / "marts"
REPORTS = ROOT / "reports"
FIGS = REPORTS / "figures"
pd.set_option("display.width", 140)
pd.set_option("display.max_columns", 30)
pd.set_option("display.float_format", lambda v: f"{v:,.4f}")
print("Raíz del proyecto:", ROOT)
"""


def build_eda() -> nbf.NotebookNode:
    nb = nbf.v4.new_notebook()
    nb.metadata.update(
        {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.12"},
        }
    )
    cells = [
        md(
            """
# 01 · Análisis exploratorio de fraude en transacciones con tarjeta

**Dataset:** 13.305.915 transacciones sintéticas (2010-01-01 a 2019-10-31), 8.914.963 etiquetadas (67,0%),
13.332 fraudes confirmados. Las tasas se calculan **sobre transacciones etiquetadas**; los volúmenes y montos
usan todas las transacciones cuando se indica.

Este notebook consume los marts generados por `python -m src.etl` y las figuras de `python -m src.analytics`.
"""
        ),
        code(SETUP),
        md("## 1. KPIs generales"),
        code(
            """
kpi = pd.read_csv(MARTS / "mart_kpis.csv").iloc[0]
resumen = pd.DataFrame({
    "Indicador": [
        "Transacciones totales", "Transacciones etiquetadas", "Cobertura de etiquetas (%)",
        "Fraudes confirmados", "Tasa de fraude sobre etiquetadas (%)", "Monto total (USD)",
        "Monto etiquetado (USD)", "Monto fraudulento (USD)", "% del monto etiquetado que es fraude",
        "Ticket promedio (USD)", "Ticket promedio fraude (USD)", "Ticket promedio no fraude (USD)",
        "Clientes activos", "Tarjetas activas", "Comercios únicos",
        "Fraudes online", "% de fraudes online", "Tasa de fraude online (%)",
        "Tasa de fraude presencial (%)", "Fraudes internacionales", "Tasa de fraude internacional (%)",
    ],
    "Valor": [
        kpi["total_transacciones"], kpi["transacciones_etiquetadas"], kpi["cobertura_etiquetas_pct"],
        kpi["fraudes"], kpi["tasa_fraude_pct"], kpi["monto_total"],
        kpi["monto_etiquetado"], kpi["monto_fraudulento"], kpi["tasa_fraude_monto_pct"],
        kpi["ticket_promedio"], kpi["ticket_promedio_fraude"], kpi["ticket_promedio_no_fraude"],
        kpi["clientes_activos"], kpi["tarjetas_activas"], kpi["comercios_unicos"],
        kpi["fraudes_online"], kpi["pct_fraudes_online"], kpi["tasa_fraude_online_pct"],
        kpi["tasa_fraude_presencial_pct"], kpi["fraudes_internacionales"], kpi["tasa_fraude_internacional_pct"],
    ],
})
resumen
"""
        ),
        md(
            """
**Lectura:** 1 de cada 669 transacciones etiquetadas es fraude (0,1495%). El ticket promedio de fraude ($110,23)
es 2,6 veces el de una transacción normal ($42,85), y el 65,85% de los fraudes ocurre en el canal online.
"""
        ),
        md("## 2. Evolución anual, mensual y por canal"),
        code(
            """
anual = pd.read_csv(MARTS / "mart_fraude_anual.csv")
display(anual[["anio", "transacciones", "etiquetadas", "fraudes", "tasa_fraude_pct",
               "monto_fraudulento", "ticket_promedio_fraude", "pct_fraudes_online"]])
display(Image(filename=str(FIGS / "01_fraude_anual.png"), width=820))
"""
        ),
        md(
            """
Hay un **drift temporal fuerte**: 2011 (37 fraudes) y 2017 (172) son años anómalamente bajos, mientras 2010 (2.573)
y 2016 (2.448) son picos. El porcentaje de fraudes online cae a 0% en 2017 y 2019, y a 5,2% en 2018: en esos años
el fraude se concentra en el canal presencial con chip. 2019 solo llega hasta el 31 de octubre.
"""
        ),
        code(
            """
canal = pd.read_csv(MARTS / "mart_fraude_canal.csv")
canal_anual = pd.read_csv(MARTS / "mart_fraude_canal_anual.csv")
display(canal[["canal_etiqueta", "etiquetadas", "fraudes", "tasa_fraude_pct", "monto_fraudulento", "ticket_promedio_fraude"]])
display(canal_anual.pivot_table(index="anio", columns="canal_etiqueta", values="fraudes", aggfunc="sum").fillna(0).astype(int))
display(Image(filename=str(FIGS / "02_fraude_canal.png"), width=760))
display(Image(filename=str(FIGS / "03_fraude_mensual.png"), width=820))
"""
        ),
        md(
            """
El **canal online** tiene una tasa de 0,8409%, 14,5× la del chip (0,0992%) y 28,5× la de banda (0,0295%).
Representa el 65,85% de los fraudes con solo el 11,7% de las transacciones etiquetadas.
"""
        ),
        md("## 3. Categorías de comercio (MCC)"),
        code(
            """
mcc = pd.read_csv(MARTS / "mart_fraude_mcc.csv")
print("Top 10 por tasa (mínimo 4.000 etiquetadas):")
display(mcc[mcc["etiquetadas"] >= 4000].sort_values("tasa_fraude_pct", ascending=False)
        .head(10)[["mcc", "categoria", "etiquetadas", "fraudes", "tasa_fraude_pct", "monto_fraudulento"]])
print("Top 10 por volumen de fraudes:")
display(mcc.sort_values("fraudes", ascending=False)
        .head(10)[["mcc", "categoria", "etiquetadas", "fraudes", "tasa_fraude_pct", "monto_fraudulento"]])
display(Image(filename=str(FIGS / "04_top_mcc_tasa.png"), width=760))
display(Image(filename=str(FIGS / "05_top_mcc_fraudes.png"), width=760))
"""
        ),
        md(
            """
**Electronics Stores** (MCC 5732) lidera la tasa con 8,57% (402 fraudes en 4.689 etiquetadas). En volumen,
**Department Stores** (2.251 fraudes), **Wholesale Clubs** (991) y **Discount Stores** (859) concentran la mayor
cantidad de casos; Department Stores sola representa el 16,9% de todos los fraudes.
"""
        ),
        md("## 4. Monto de la transacción y geografía"),
        code(
            """
monto = pd.read_csv(MARTS / "mart_fraude_monto.csv").sort_values("orden")
display(monto[["rango_monto", "etiquetadas", "fraudes", "tasa_fraude_pct", "monto_fraudulento"]])
estado = pd.read_csv(MARTS / "mart_fraude_estado.csv")
region = estado.groupby("region", as_index=False)[["etiquetadas", "fraudes"]].sum()
region["tasa_fraude_pct"] = (region["fraudes"] / region["etiquetadas"] * 100).round(4)
display(region.sort_values("fraudes", ascending=False))
print("Top 10 estados/países por fraudes:")
display(estado.sort_values("fraudes", ascending=False).head(10))
display(Image(filename=str(FIGS / "06_distribucion_monto.png"), width=760))
display(Image(filename=str(FIGS / "08_fraude_region.png"), width=760))
"""
        ),
        md(
            """
La tasa crece con el monto: 1,12% en $250–500 y 1,23% en $500+ frente a 0,07–0,15% por debajo de $100.
En geografía, el **comercio internacional** tiene tasa 5,58% (Italia 65,04% y Haití 95,83%, valores extremos del
dataset sintético) frente a 0,0158% en EE. UU.; el grupo “sin estado / no presencial” (online) concentra 8.779 fraudes.
"""
        ),
        md("## 5. Hora, día, tarjetas y errores de validación"),
        code(
            """
hora_dia = pd.read_csv(MARTS / "mart_fraude_hora_dia.csv")
por_hora = hora_dia.groupby("hora", as_index=False)[["etiquetadas", "fraudes"]].sum()
por_hora["tasa_fraude_pct"] = (por_hora["fraudes"] / por_hora["etiquetadas"] * 100).round(4)
display(por_hora.sort_values("tasa_fraude_pct", ascending=False).head(6))
display(por_hora.sort_values("tasa_fraude_pct").head(5))
tarjeta = pd.read_csv(MARTS / "mart_fraude_tarjeta.csv")
print("Tasa por tipo de tarjeta:")
tipo = tarjeta.groupby("tipo_tarjeta", as_index=False)[["etiquetadas", "fraudes"]].sum()
tipo["tasa_fraude_pct"] = (tipo["fraudes"] / tipo["etiquetadas"] * 100).round(4)
display(tipo.sort_values("tasa_fraude_pct", ascending=False))
errores = pd.read_csv(MARTS / "mart_fraude_errores.csv")
display(errores.sort_values("etiquetadas", ascending=False).head(8)[["error", "etiquetadas", "fraudes", "tasa_fraude_pct"]])
demo = pd.read_csv(MARTS / "mart_fraude_demografia.csv")
display(demo.sort_values("tasa_fraude_pct", ascending=False).head(10))
display(Image(filename=str(FIGS / "07_heatmap_hora_dia.png"), width=760))
display(Image(filename=str(FIGS / "09_fraude_tarjeta_errores.png"), width=820))
"""
        ),
        md(
            """
- **Hora:** el pico está a media mañana (domingo 10:00 con 0,436%); la madrugada (0:00–4:00) casi no tiene fraude.
- **Tarjetas:** las *prepaid* tienen mayor tasa (~0,23–0,24%) que crédito (~0,16%) y débito (~0,14%).
- **Errores:** `Bad CVV` (3,40%), `Bad Expiration` (1,32%) y `Bad Card Number` (1,13%) multiplican la tasa base
  (0,1455%); son eventos raros (≤0,16% de las transacciones) pero muy informativos.
- La variable `card_on_dark_web` es constante (“No”) en todo el dataset: no aporta señal.
"""
        ),
        md("## 6. Clientes de mayor riesgo"),
        code(
            """
clientes = pd.read_csv(MARTS / "mart_fraude_cliente.csv")
display(clientes.sort_values(["fraudes", "monto_fraudulento"], ascending=False)
        .head(10)[["client_id", "edad", "genero", "puntaje_credito", "etiquetadas", "fraudes",
                   "tasa_fraude_pct", "monto_fraudulento"]])
"""
        ),
        md(
            """
## 7. Conclusiones del EDA

1. El fraude es raro (0,1495%) pero de ticket alto ($110,23): el modelo y las reglas deben optimizar precisión/recall,
   no accuracy.
2. **Canal online**, **comercio internacional**, **ticket ≥ $250**, **categorías como Electronics** y **errores de
   validación** son las señales más fuertes.
3. Existe un **drift temporal marcado** (2011, 2017 y el canal online en 2017/2019), lo que obliga a validar el modelo
   en un año futuro y a reentrenarlo periódicamente.
4. Las limitaciones del dataset (33% sin etiqueta, datos sintéticos, sin historial secuencial) se documentan en
   `docs/metodologia.md`; los hallazgos completos, en `docs/hallazgos.md`.
"""
        ),
    ]
    nb.cells = cells
    return nb


def build_model() -> nbf.NotebookNode:
    nb = nbf.v4.new_notebook()
    nb.metadata.update(
        {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.12"},
        }
    )
    cells = [
        md(
            """
# 02 · Modelado predictivo de fraude

**Objetivo:** estimar la probabilidad de fraude de una transacción y comparar dos enfoques con un split temporal estricto.

- **Entrenamiento:** 2010–2017 — todos los fraudes (10.343) + 600.000 no fraude muestreados = 610.343 filas.
- **Validación:** 2018 completo (934.599 filas, 1.629 fraudes) — se elige el modelo y se fija el umbral.
- **Test:** 2019 completo hasta 31-oct (777.339 filas, 1.360 fraudes) — solo se usa para reportar.

Modelos: **Regresión Logística** (baseline) e **HistGradientBoostingClassifier**, ambos con `class_weight='balanced'`.
Este notebook lee `reports/metrics_modelo.json` y las tablas/figuras generadas por `python -m src.model`.
"""
        ),
        code(SETUP),
        md("## 1. Datos y configuración"),
        code(
            """
metrics = json.loads((REPORTS / "metrics_modelo.json").read_text(encoding="utf-8"))
datos = pd.DataFrame(metrics["datos"]).T[["filas", "fraudes", "descripcion"]]
display(datos)
print("Mejor modelo (por PR-AUC de validación):", metrics["mejor_modelo"])
print("Criterio:", metrics["criterio_seleccion"])
print("Umbral recomendado (max F1 en validación):", metrics["umbral_recomendado"])
print("Umbral recall >= 80% (validación):", metrics["umbral_recall80"])
print("Iteraciones HGB:", metrics["iteraciones_hgb"])
print("Nº de variables:", len(metrics["features"]["numericas"]) + len(metrics["features"]["categoricas"]))
print("Numéricas:", metrics["features"]["numericas"])
print("Categóricas:", metrics["features"]["categoricas"])
"""
        ),
        md("## 2. Comparación de modelos"),
        code(
            """
nombre = {"Regresion Logistica": "Regresión Logística", "HistGradientBoosting": "HistGradientBoosting"}
filas = []
for clave, res in metrics["modelos"].items():
    filas.append({
        "Modelo": nombre[clave],
        "PR-AUC val.": res["pr_auc_validacion"],
        "ROC-AUC val.": res["roc_auc_validacion"],
        "PR-AUC test": res["pr_auc_test"],
        "ROC-AUC test": res["roc_auc_test"],
        "Umbral F1 (val.)": res["umbral_f1_validacion"],
        "Recall @F1": res["test_umbral_f1"]["recall"],
        "Precisión @F1": res["test_umbral_f1"]["precision"],
        "F1 test": res["test_umbral_f1"]["f1"],
        "Alertas test": res["test_umbral_f1"]["alertas"],
    })
comparacion = pd.DataFrame(filas).set_index("Modelo")
comparacion
"""
        ),
        code(
            """
display(pd.read_csv(REPORTS / "tables" / "comparacion_modelos.csv"))
display(Image(filename=str(FIGS / "10_curva_pr.png"), width=700))
display(Image(filename=str(FIGS / "11_curva_roc.png"), width=700))
"""
        ),
        md(
            """
### Interpretación

- El **PR-AUC** es la métrica adecuada ante una prevalencia de 0,175% en test (la línea base es ~0,00175).
  La regresión logística obtiene un PR-AUC de test ≈0,70 y ROC-AUC ≈0,999; HistGradientBoosting queda por debajo.
- La razón probable es el **drift temporal**: en 2018–2019 el fraude online desaparece, y los árboles entrenados con
  2010–2017 (85–95% de fraudes online) sobreajustan combinaciones de año/canal que dejan de existir. La regresión
  logística generaliza mejor con relaciones aditivas simples (canal, país, monto, errores).
- La selección se hizo con el PR-AUC de **validación (2018)**; el conjunto de test (2019) no se usó para elegir modelo
  ni umbral.
"""
        ),
        md("## 3. Umbrales de decisión y matriz de confusión"),
        code(
            """
umbrales = pd.read_csv(REPORTS / "tables" / "umbrales_modelo.csv")
umbrales["modelo"] = umbrales["modelo"].map(nombre)
columnas = ["modelo", "escenario", "umbral", "precision", "recall", "f1", "tp", "fp", "fn", "alertas", "tasa_alerta_pct"]
display(umbrales[columnas].style.format({
    "umbral": "{:.4f}", "precision": "{:.3f}", "recall": "{:.3f}", "f1": "{:.3f}",
    "tp": "{:,}", "fp": "{:,}", "fn": "{:,}", "alertas": "{:,}", "tasa_alerta_pct": "{:.2f}%",
}))
mejor = metrics["modelos"][metrics["mejor_modelo"]]
print("Test @ umbral F1 recomendado:", mejor["test_umbral_f1"])
print("Test @ umbral 0.5:", mejor["test_umbral_0_5"])
print("Test @ umbral recall>=80%:", mejor["test_umbral_recall80"])
display(Image(filename=str(FIGS / "14_umbral_precision_recall.png"), width=760))
display(Image(filename=str(FIGS / "12_matriz_confusion.png"), width=560))
"""
        ),
        md(
            """
El umbral óptimo de F1 en validación es muy alto (~0,998) porque `class_weight='balanced'` desplaza las probabilidades
hacia arriba y no están calibradas. En test 2019, con el umbral de F1 (0,9983) el modelo emite **1.805 alertas**
(0,232% de las transacciones), detecta 1.055 de 1.360 fraudes (recall 77,6%) con precisión 58,5% y F1 0,667.
Con el umbral por defecto (0,5) dispararía 44.611 alertas (5,74%) para capturar todos los fraudes; con el umbral de
recall ≥80% (0,9975) emite 2.231 alertas y detecta 1.155 fraudes (84,9%, precisión 51,8%). La elección final es una
decisión de costo de negocio (revisión manual vs. fraude no detectado). HistGradientBoosting, con su propio umbral
(0,9799), obtiene F1 0,686 en test pero menor recall (68,2%) y menor PR-AUC (0,6752).
"""
        ),
        md("## 4. Importancia de variables"),
        code(
            """
imp = pd.DataFrame(metrics["importancia_variables"]).sort_values("importancia_media", ascending=False)
display(imp.head(15).reset_index(drop=True))
display(Image(filename=str(FIGS / "13_importancia_variables.png"), width=780))
"""
        ),
        md(
            """
La importancia por permutación mide cuánto cae el PR-AUC al permutar aleatoriamente cada variable en una muestra
estratificada del test. Dominan **estado/país del comercio** (0,895) y **categoría MCC** (0,200); el resto aporta poco
marginalmente. Monto, canal y día de la semana tienen valores cercanos a cero o negativos porque su señal queda absorbida
por país y MCC (correlación entre variables).
"""
        ),
        md("## 5. Distribución de scores y conclusiones"),
        code(
            """
hist = pd.read_csv(REPORTS / "tables" / "distribucion_scores.csv")
tabla_bins = hist.pivot_table(index="bin_inicio", columns="clase", values="transacciones", aggfunc="sum").fillna(0).astype(int)
display(tabla_bins.tail(15))
display(Image(filename=str(FIGS / "15_distribucion_scores.png"), width=760))
"""
        ),
        md(
            """
### Conclusiones

1. **Modelo elegido:** Regresión Logística con `class_weight='balanced'` y umbral 0,9983 (máximo F1 en validación).
   En test 2019: PR-AUC 0,7012, ROC-AUC 0,9986, recall 77,6%, precisión 58,5%, F1 0,667, con 1.805 alertas (0,232%).
   HistGradientBoosting quedó por detrás en PR-AUC (0,6752 en test; 0,6234 en validación) aunque su F1 en test con su
   propio umbral fue levemente superior (0,686 vs. 0,667). La regla de selección predefinida (PR-AUC de validación)
   eligió la regresión logística.
2. **El umbral es una palanca de negocio:** maximizar F1, priorizar recall ≥80% o usar 0,5 producen matrices de
   confusión muy distintas (ver tabla): desde 1.805 alertas hasta 44.611.
3. **Drift:** el patrón online→presencial de 2017–2019 degrada a los árboles; en producción conviene monitorear la
   distribución de canal y reentrenar con ventanas recientes.
4. **Mejoras posibles:** calibración isotónica/Platt, variables de comportamiento secuencial (velocidad, historial del
   cliente), ajuste de costo por falso positivo/negativo y validación cruzada temporal con múltiples ventanas.
"""
        ),
    ]
    nb.cells = cells
    return nb


def execute(nb: nbf.NotebookNode, path: Path) -> None:
    client = NotebookClient(
        nb,
        timeout=600,
        kernel_name="python3",
        resources={"metadata": {"path": str(ROOT)}},
    )
    client.execute()
    nbf.write(nb, path)
    print(f"Notebook ejecutado -> {path}")


def main() -> None:
    os.chdir(ROOT)
    execute(build_eda(), NB_DIR / "01_analisis_exploratorio.ipynb")
    execute(build_model(), NB_DIR / "02_modelado_fraude.ipynb")


if __name__ == "__main__":
    main()
