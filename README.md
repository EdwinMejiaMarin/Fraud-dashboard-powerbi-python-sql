# Análisis de fraude en transacciones con tarjeta

Proyecto de análisis de datos sobre **13.305.915 transacciones con tarjeta** (dataset sintético de Kaggle, 2010–2019):
exploración con Python, consultas en SQL Server, modelo de *machine learning* para priorizar transacciones sospechosas
y diseño de un tablero en Power BI.

![Vista previa del tablero de fraude](images/dashboard_preview.png)

> La imagen es una vista previa de referencia generada con matplotlib a partir de los resultados; la guía para armar
> el tablero en Power BI está en [`powerbi/README.md`](powerbi/README.md).

## Objetivo

Responder tres preguntas de negocio:

1. ¿Qué patrones distinguen las transacciones fraudulentas?
2. ¿Cómo explorar y resumir 13,3 millones de transacciones con SQL y Python?
3. ¿Qué tan bien puede un modelo priorizar transacciones para revisión manual?

## Herramientas

- **Python 3.12:** pandas, DuckDB, scikit-learn, matplotlib y seaborn.
- **SQL Server (Express) y SSMS:** base `FraudAnalytics` con tabla de hechos, dimensiones y consultas analíticas.
- **Power BI:** modelo estrella, medidas DAX y tema de colores listos para armar el tablero.
- **Jupyter Notebook** en Visual Studio Code.

## Los datos

- **Dataset:** [Fraud Detection / transactions-fraud-datasets](https://www.kaggle.com/datasets/computingvictor/transactions-fraud-datasets)
  (Kaggle, sintético): `transactions_data.csv`, `train_fraud_labels.json`, `users_data.csv`, `cards_data.csv` y
  `mcc_codes.json`.
- **Período:** 2010-01-01 a 2019-10-31. **13.305.915** transacciones, **8.914.963** etiquetadas (67,0%) y
  **13.332** fraudes confirmados.
- **Privacidad:** se excluyen `card_number` y `cvv` de todos los archivos del proyecto; solo se conserva `card_last4`.
- Los archivos originales (1,35 GB) y el Parquet intermedio no se incluyen en el repositorio; deben descargarse de
  Kaggle en `data/raw/`.

## Hallazgos principales

| Pregunta | Hallazgo |
|---|---|
| ¿Qué tan frecuente es el fraude? | 13.332 fraudes sobre 8.914.963 transacciones etiquetadas: **0,1495%** (1 de cada 669), por **$1,47 M** en un volumen de $571,84 M. |
| ¿El fraude mueve tickets distintos? | Sí: ticket promedio de fraude **$110,23** frente a $42,85 de una transacción normal (2,6×). |
| ¿Qué canal es más riesgoso? | **Online** tiene tasa 0,8409% frente a chip 0,0992% y banda 0,0295%. Aporta el **65,85%** de los fraudes (8.779) con solo 11,7% de las transacciones etiquetadas. |
| ¿Influye la geografía? | El comercio internacional tiene tasa **5,577%** frente a 0,0158% en EE. UU.; Italia (65,04%) y Haití (95,83%) son valores extremos del dataset sintético. El grupo sin estado (online) concentra 8.779 fraudes. |
| ¿Qué categorías de comercio (MCC) concentran el riesgo? | **Electronics Stores** lidera la tasa con **8,57%** (402 fraudes en 4.689 etiquetadas). En volumen mandan Department Stores (2.251 fraudes, 16,9% del total), Wholesale Clubs (991) y Discount Stores (859). |
| ¿El monto importa? | La tasa sube con el ticket: 1,23% en compras de $500+ y 1,12% en $250–500, frente a 0,07–0,15% por debajo de $100. |
| ¿Hay señales en los errores de validación? | Sí: `Bad CVV` 3,40%, `Bad Expiration` 1,32% y `Bad Card Number` 1,13%, frente a 0,1455% sin error. Son eventos raros pero muy informativos. |
| ¿Hay un horario de riesgo? | El pico está a media mañana (domingo 10:00, 0,436%); la madrugada casi no registra fraude. |
| ¿El comportamiento es estable en el tiempo? | No: hay **drift temporal**. 2011 (37 fraudes) y 2017 (172) son años anómalamente bajos, y el fraude online cae a 0% en 2017 y 2019. Por eso el modelo se valida en un año futuro. |
| ¿La variable `card_on_dark_web` aporta? | No: es constante ("No") en todo el dataset. |

## Modelo de detección

Split temporal estricto: entrenamiento 2010–2017 (todos los fraudes + 600.000 no fraude muestreados = 610.343 filas),
validación 2018 completa (934.599 filas, 1.629 fraudes) y test 2019 hasta octubre (777.339 filas, 1.360 fraudes).
El modelo y el umbral se eligen solo con validación.

| Modelo | PR-AUC val. | PR-AUC test | ROC-AUC test | Recall @F1 | Precisión @F1 | F1 test | Umbral | Alertas test |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Regresión Logística** (elegida) | **0,6650** | **0,7198** | 0,9987 | 79,6% | 60,0% | 0,684 | 0,9984 | 1.805 (0,232%) |
| HistGradientBoosting | 0,5667 | 0,5848 | 0,9978 | 63,7% | 60,1% | 0,619 | 0,9766 | 1.440 (0,185%) |

- La prevalencia de fraude en test es 0,175%; el PR-AUC del modelo (0,7198) la supera ~400 veces.
- El umbral es una decisión de negocio: con 0,9984 el modelo emite 1.805 alertas y detecta 1.083 de 1.360 fraudes;
  con 0,5 dispararía 44.620 alertas; con el umbral de recall ≥80% (0,9978) detecta 1.155 fraudes (84,9%) con 2.139 alertas.
- Importancia por permutación: dominan **estado/país del comercio** (0,897) y **categoría MCC** (0,182); monto, día y
  hora quedan absorbidos por su correlación con esas variables.

| Exploración | Modelo |
|---|---|
| ![Fraude por canal](images/02_fraude_canal.png) | ![Importancia de variables](images/13_importancia_variables.png) |

## SQL Server

La base `FraudAnalytics` en `.\SQLEXPRESS` contiene `dbo.fact_transactions` (13.305.915 filas), las dimensiones
`dim_users`, `dim_cards`, `dim_mcc`, `dim_channel` y `dim_date`, y las consultas de negocio en
[`sql/consultas_fraude.sql`](sql/consultas_fraude.sql) (resumen general, fraude por año, canal, MCC, estado, hora, tarjeta,
clientes y calidad). La salida real está en [`sql/resultados_consultas.txt`](sql/resultados_consultas.txt).

```powershell
sqlcmd -S .\SQLEXPRESS -E -C -d FraudAnalytics -i sql\consultas_fraude.sql
```

## Power BI

En [`powerbi/`](powerbi/README.md) están el modelo estrella en CSV (`modelo_estrella/`, con una muestra reproducible de
100.000 transacciones), las medidas DAX (`medidas.dax`), el tema de colores (`tema_fraude.json`) y la guía paso a paso
para armar las páginas de Resumen ejecutivo y Patrones de riesgo.

## Cómo ejecutarlo

1. Clona o descarga el repositorio y ábrelo como carpeta en **Visual Studio Code**.
2. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```
3. Descarga el dataset de Kaggle y copia los 5 archivos a `data/raw/`.
4. Ejecuta el pipeline (genera dimensiones, marts, figuras, resultados y el modelo):
   ```bash
   python -m src.etl
   python -m src.analytics
   python -m src.model
   ```
5. Abre los notebooks y pulsa **Run All**:
   - `notebooks/01_analisis_exploratorio.ipynb`: KPIs, evolución anual/mensual, canal, MCC, montos, región, hora, tarjetas, errores y clientes.
   - `notebooks/02_modelado_fraude.ipynb`: split temporal, comparación de modelos, curvas PR/ROC, umbrales, matriz de confusión e importancia.

Los notebooks ya están ejecutados con sus salidas y leen los resultados versionados en `data/processed/` e `images/`;
para correrlos no necesitas descargar los 1,35 GB de datos crudos.

## Estructura del repositorio

```text
├── README.md
├── requirements.txt
├── notebooks/
│   ├── 01_analisis_exploratorio.ipynb
│   └── 02_modelado_fraude.ipynb
├── src/
│   ├── config.py          # rutas y parámetros
│   ├── etl.py             # DuckDB: limpieza, dimensiones, marts y muestra Power BI
│   ├── analytics.py       # figuras del EDA y hallazgos
│   └── model.py           # regresión logística, HistGradientBoosting y métricas
├── data/
│   ├── raw/               # dataset de Kaggle (no versionado)
│   ├── interim/           # Parquet limpio y CSV para SQL (no versionado)
│   └── processed/         # dimensiones, 13 marts y resultados del modelo (versionados)
├── images/                # 15 figuras + vista previa del tablero
├── sql/
│   ├── consultas_fraude.sql
│   └── resultados_consultas.txt
└── powerbi/
    ├── README.md
    ├── medidas.dax
    ├── tema_fraude.json
    └── modelo_estrella/
```

## Limitaciones

- **Dataset sintético:** relaciones extremas como Italia/Haití o la desaparición del fraude online en 2019 no deben
  interpretarse como evidencia del mundo real.
- 33% de las transacciones no tienen etiqueta; las tasas asumen que el etiquetado faltante no sesga el riesgo.
- **Drift temporal fuerte:** el modelo necesita reentrenamiento y monitoreo continuos.
- Sin variables secuenciales (velocidad, historial reciente) ni catálogo de comercios; `card_on_dark_web` es constante.
- El modelo es una herramienta de **priorización para revisión manual**, no una decisión automática de bloqueo.
- El archivo `.pbix` de Power BI no se incluye: el tablero se construye siguiendo la guía de `powerbi/README.md`.

## Autor

**Edwin Mejia** · [LinkedIn](https://www.linkedin.com/in/edwin-andres-mejia-marin-6a3646368/) ·
[edwinandresmejiamarin@gmail.com](mailto:edwinandresmejiamarin@gmail.com) ·
[edwin.mejia@utp.edu.co](mailto:edwin.mejia@utp.edu.co)
