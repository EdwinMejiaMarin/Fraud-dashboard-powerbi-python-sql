<p align="center">
  <h1 align="center">💳 Analítica de Fraude en Transacciones con Tarjeta</h1>
  <p align="center">
    Pipeline end-to-end de datos: ETL con DuckDB, Data Warehouse en SQL Server/MySQL,
    EDA, machine learning, dashboard en Streamlit y modelo estrella para Power BI.
  </p>
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white">
  <img alt="pandas" src="https://img.shields.io/badge/pandas-3.x-150458?logo=pandas&logoColor=white">
  <img alt="DuckDB" src="https://img.shields.io/badge/DuckDB-1.x-FFF000?logo=duckdb&logoColor=black">
  <img alt="scikit-learn" src="https://img.shields.io/badge/scikit--learn-1.9-F7931E?logo=scikitlearn&logoColor=white">
  <img alt="Streamlit" src="https://img.shields.io/badge/Streamlit-app-FF4B4B?logo=streamlit&logoColor=white">
  <img alt="SQL Server" src="https://img.shields.io/badge/SQL%20Server-Express-CC2927?logo=microsoftsqlserver&logoColor=white">
  <img alt="Power BI" src="https://img.shields.io/badge/Power%20BI-modelo%20estrella-F2C811?logo=powerbi&logoColor=black">
  <img alt="License" src="https://img.shields.io/badge/License-MIT-green">
</p>

![Vista previa del tablero de fraude](reports/figures/dashboard_preview.png)

> **Vista previa estilizada** generada con `python -m src.dashboard_preview` a partir de los marts del proyecto.
> El dashboard interactivo real está en `app/dashboard.py` (Streamlit) y el instructivo de Power BI en
> [`docs/guia_power_bi.md`](docs/guia_power_bi.md).

---

## 📌 Descripción

Análisis completo de **13.305.915 transacciones con tarjeta** (dataset sintético de Kaggle, 2010-01-01 a 2019-10-31)
para responder tres preguntas:

1. **¿Qué patrones distinguen las transacciones fraudulentas?**
2. **¿Cómo construir un data warehouse y tableros reproducibles?**
3. **¿Qué tan bien puede un modelo priorizar transacciones para revisión manual?**

El proyecto es reproducible de punta a punta: desde los CSV crudos hasta la base en SQL Server, los marts, las
figuras, los notebooks ejecutados, el modelo entrenado, el dashboard de Streamlit y el modelo estrella de Power BI.

> ⚠️ **Datos sintéticos y minimización:** el dataset es sintético (no contiene personas reales). Aun así, `card_number`
> y `cvv` se excluyen de todos los productos versionados; solo se conserva `card_last4`.

---

## 🔍 Hallazgos principales

| Indicador | Valor |
|---|---:|
| Transacciones totales | 13.305.915 |
| Transacciones etiquetadas (cobertura) | 8.914.963 (67,0%) |
| Fraudes confirmados | 13.332 |
| **Tasa de fraude sobre etiquetadas** | **0,1495%** (1 de cada 669) |
| Monto total / monto fraudulento | $571,84 M / $1,47 M |
| Ticket promedio de fraude vs. no fraude | **$110,23** vs. $42,85 (2,6×) |
| Fraudes online | 8.779 (**65,85%** de los fraudes) |
| Tasa online vs. presencial | **0,8409%** vs. 0,0578% (14,5× vs. chip) |

**Patrones más fuertes:**

- **Canal:** online 0,8409% > chip 0,0992% > banda 0,0295%. Online es el 11,7% de las transacciones etiquetadas pero el 65,85% de los fraudes.
- **Geografía:** comercio internacional 5,577% (Italia 65,04% y Haití 95,83%, valores extremos del dataset sintético)
  frente a 0,0158% en EE. UU.; el grupo sin estado (online) concentra 8.779 fraudes (0,8378%).
- **MCC:** Electronics Stores (5732) lidera la tasa con **8,57%**; Department Stores (2.251 fraudes), Wholesale Clubs
  (991) y Discount Stores (859) lideran el volumen.
- **Monto:** la tasa sube con el ticket: 1,12% en $250–500 y 1,23% en $500+ frente a 0,07–0,15% por debajo de $100.
- **Errores de validación:** `Bad CVV` 3,40%, `Bad Expiration` 1,32%, `Bad Card Number` 1,13% (vs. 0,1455% sin error).
- **Hora:** pico a media mañana (domingo 10:00: 0,436%); madrugada casi sin fraude.
- **Drift temporal:** 2011 (37 fraudes) y 2017 (172) son años anómalamente bajos; el fraude online cae a 0% en 2017 y
  2019. Esto motiva el split temporal estricto del modelo.

📄 Detalle completo en [`docs/hallazgos.md`](docs/hallazgos.md).

---

## 🤖 Modelo de detección

Split temporal: entrenamiento 2010–2017 (todos los fraudes + 600.000 no fraude muestreados), validación 2018 completa
(934.599 filas, 1.629 fraudes) y test 2019 (777.339 filas, 1.360 fraudes). El modelo y el umbral se eligen **solo con
validación**; el test se reserva para reportar.

| Modelo | PR-AUC val. | PR-AUC test | ROC-AUC test | Recall @F1 | Precisión @F1 | F1 test | Umbral (val.) | Alertas test |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Regresión Logística** (elegida) | **0,6477** | **0,7012** | 0,9986 | 77,6% | 58,5% | 0,667 | 0,9983 | 1.805 (0,232%) |
| HistGradientBoosting | 0,6234 | 0,6752 | 0,9985 | 68,2% | 69,0% | 0,686 | 0,9799 | 1.346 (0,173%) |

- La línea base de PR-AUC es la prevalencia de test (0,175%); el modelo la supera ~400×.
- Con umbral 0,5 el modelo dispararía 44.611 alertas (5,74%); con el umbral de F1 emite 1.805 alertas (0,232%) y
  detecta 1.055 de 1.360 fraudes. Con el umbral de recall ≥80% (0,9975) detecta 1.155 fraudes (84,9%) con 2.231 alertas.
- Importancia por permutación: dominan **estado/país del comercio** (0,895) y **categoría MCC** (0,200); monto y canal
  quedan absorbidos por su correlación con esas variables.
- Artefactos: [`reports/metrics_modelo.json`](reports/metrics_modelo.json), figuras `10–15` en
  [`reports/figures/`](reports/figures/) y notebook [`notebooks/02_modelado_fraude.ipynb`](notebooks/02_modelado_fraude.ipynb).

---

## 🧱 Arquitectura

```mermaid
flowchart LR
    subgraph RAW["data/raw (ignorado en Git)"]
        T[transactions_data.csv 13,3M] --- L[train_fraud_labels.json 8,9M]
        U[users_data.csv] --- C[cards_data.csv]
        M[mcc_codes.json]
    end

    ETL["src/etl.py · DuckDB"] --> P["Parquet limpio (190 MB) + CSV hechos (1,2 GB)"]
    ETL --> D["dim_*.csv + 13 marts agregados"]
    P --> DW1[("SQL Server · FraudAnalytics")]
    P --> DW2[("MySQL · fraud_analytics")]
    D --> ST["Streamlit · app/dashboard.py"]
    D --> PB["Power BI · modelo estrella + DAX + tema"]
    P --> ML["src/model.py · scikit-learn"]
    ML --> R["metrics_modelo.json · figuras 10–15"]
    R --> ST
    DW1 --> Q["reports/sql/consultas_sqlserver.txt"]
```

| Etapa | Comando | Salida |
|---|---|---|
| 1. ETL | `python -m src.etl` | dims, `transactions_clean.parquet`, `fact_transactions.csv`, marts, muestra Power BI |
| 2. EDA | `python -m src.analytics` | figuras `01–09`, `hallazgos.json`, `calidad_datos.csv` |
| 3. Modelo | `python -m src.model` | modelo `.joblib`, `metrics_modelo.json`, tablas, figuras `10–15` |
| 4. Vista previa | `python -m src.dashboard_preview` | `dashboard_preview.png` |
| 5. SQL Server | `python -m src.load_sqlserver` | BD `FraudAnalytics` (13,3M hechos, star schema, 6 índices, 4 FK, 1 CHECK) + consultas |
| 6. MySQL (opcional) | `python -m src.load_mysql` | BD `fraud_analytics` (requiere contraseña en `.env`) |
| 7. Notebooks | `python scripts/build_notebooks.py` | `notebooks/01_*.ipynb` y `02_*.ipynb` ejecutados |
| 8. Dashboard | `streamlit run app/dashboard.py` | App web interactiva (4 páginas) |
| 9. Calidad | `pytest` · `ruff check src app scripts tests` | 12 pruebas y lint |

Más detalle en [`docs/arquitectura.md`](docs/arquitectura.md) y [`docs/metodologia.md`](docs/metodologia.md).

---

## 📁 Estructura del repositorio

```text
.
├── app/dashboard.py                 # Dashboard Streamlit (Resumen, Patrones, Modelo, Metodología)
├── data/
│   ├── raw/                         # (gitignored) CSV/JSON originales de Kaggle
│   ├── interim/                     # (gitignored) Parquet limpio y CSV masivo de hechos
│   └── processed/                   # Dimensiones + marts agregados (versionados)
├── docs/
│   ├── arquitectura.md              # Diagrama y decisiones de diseño
│   ├── metodologia.md               # ETL, calidad, modelado, reproducibilidad
│   ├── hallazgos.md                 # Resultados de negocio con cifras
│   ├── diccionario_datos.md         # Esquema estrella, columnas y fórmulas de KPIs
│   └── guia_power_bi.md             # Paso a paso para armar el tablero en Power BI
├── notebooks/
│   ├── 01_analisis_exploratorio.ipynb   # EDA con salidas y figuras embebidas
│   └── 02_modelado_fraude.ipynb         # Comparación de modelos, umbrales e importancia
├── powerbi/
│   ├── dax/medidas.dax              # +25 medidas DAX
│   ├── modelo_estrella/             # CSV listos (dims, marts y muestra de 100k hechos)
│   ├── tema/tema_fraude.json        # Tema de colores
│   └── README.md
├── reports/
│   ├── figures/                     # 16 PNG (EDA, modelo y vista previa del tablero)
│   ├── tables/                      # CSV/JSON de métricas, calidad, umbrales e importancia
│   ├── sql/consultas_sqlserver.txt  # Salida real de las consultas en SQL Server
│   └── metrics_modelo.json
├── scripts/build_notebooks.py       # Construye y ejecuta los notebooks con nbclient
├── sql/
│   ├── sqlserver/01..04             # Esquema, BULK INSERT, índices/FK/CHECK, consultas
│   └── mysql/01..04                 # Equivalentes MySQL + LOAD DATA LOCAL INFILE
├── src/
│   ├── config.py · etl.py · analytics.py · model.py
│   ├── dashboard_preview.py · load_sqlserver.py · load_mysql.py
├── tests/                           # Pruebas de humo (marts, Power BI, modelo, dashboard)
├── .github/workflows/ci.yml         # CI: ruff + pytest
├── .env.example · .gitignore · LICENSE · pyproject.toml · requirements.txt
└── README.md
```

---

## 🚀 Inicio rápido

Requisitos: **Python 3.12+** (SQL Server, MySQL y Power BI son opcionales para correr el pipeline de Python).

```powershell
git clone https://github.com/TU-USUARIO/fraude-transacciones-tarjeta.git
cd fraude-transacciones-tarjeta

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 1) Descargar el dataset de Kaggle y copiar los archivos a data/raw/
#    https://www.kaggle.com/datasets/computingvictor/transactions-fraud-datasets
#    Archivos: transactions_data.csv, train_fraud_labels.json, users_data.csv,
#              cards_data.csv, mcc_codes.json

# 2) Ejecutar el pipeline
python -m src.etl
python -m src.analytics
python -m src.model
python -m src.dashboard_preview
python scripts/build_notebooks.py
python -m pytest
```

Tiempos aproximados en un equipo de escritorio: ETL ~1–2 min (luego ~30 s con caché), EDA ~8 s, modelo ~2 min,
notebooks ~15 s, tests ~10 s.

> **Datos crudos:** no se versionan (~1,4 GB). El repositorio sí incluye dimensiones, marts agregados, la muestra de
> 100.000 hechos para Power BI, figuras, notebooks ejecutados y métricas. Para regenerar todo desde cero se necesitan
> los archivos de Kaggle en `data/raw/`.

---

## 📊 Dashboard interactivo (Streamlit)

```powershell
streamlit run app/dashboard.py
```

Cuatro páginas:

1. **Resumen ejecutivo:** KPIs, fraude anual, distribución por canal, evolución mensual y regiones.
2. **Patrones de fraude:** heatmap día × hora, top MCC (tasa/volumen), rangos de monto, tarjetas, errores, estados/países,
   demografía y top clientes.
3. **Modelo predictivo:** comparación de modelos, curvas PR/ROC, matrices de confusión, umbrales, importancia de variables.
4. **Datos y metodología:** calidad, decisiones metodológicas, limitaciones y advertencias de uso.

El dashboard lee los marts (`data/processed/marts/`) y `reports/metrics_modelo.json`; no necesita los datos crudos.
Las pruebas de UI usan `streamlit.testing.v1.AppTest` sobre las cuatro páginas.

---

## 🗄️ SQL Server y MySQL

### SQL Server (cargado y verificado en esta máquina)

- Instancia `.\SQLEXPRESS`, autenticación de Windows, base `FraudAnalytics`.
- **13.305.915** filas en `dbo.fact_transactions`, **13.332** fraudes, **8.914.963** etiquetadas; 6 índices (PK clustered,
  4 no clustered y el filtrado `IX_fact_fraude WHERE is_fraud = 1`), 4 claves foráneas y 1 restricción CHECK
  (`is_fraud` es NULL si y solo si `is_labeled = 0`).
- Salida de las 9 consultas analíticas en [`reports/sql/consultas_sqlserver.txt`](reports/sql/consultas_sqlserver.txt).

```powershell
python -m src.load_sqlserver              # esquema + BULK INSERT + índices + consultas (~6 min)
python -m src.load_sqlserver --solo-indices   # solo índices/FK y consultas
```

Scripts: `sql/sqlserver/01_schema.sql`, `02_load_bulk.sql`, `03_indexes_constraints.sql`, `04_consultas_analiticas.sql`.

### MySQL (scripts listos; requiere credenciales)

El servicio MySQL está instalado, pero no se dispone de una contraseña válida para `root`. Para cargarlo:

```powershell
Copy-Item .env.example .env
# editar .env con MYSQL_PASSWORD (y usuario/host si aplica)
python -m src.load_mysql
```

El cargador (`pymysql`) ejecuta `sql/mysql/01_schema.sql`, carga dims y hechos con `LOAD DATA LOCAL INFILE`
(`02_load_data.sql`), crea índices, FK y CHECK (`03_indexes.sql`) y deja disponibles las consultas equivalentes
(`04_consultas_analiticas.sql`). El esquema es InnoDB/utf8mb4 y las reglas de integridad son las mismas que en SQL Server.

---

## 📈 Power BI

El repositorio incluye todo para construir el tablero en ~10 minutos:

- **Modelo estrella:** `powerbi/modelo_estrella/` con `dim_users`, `dim_cards` (sin PAN/CVV), `dim_mcc`, `dim_channel`,
  `dim_date`, `fact_transacciones_muestra.csv` (100.000 hechos) y los 13 marts agregados.
- **Medidas DAX:** `powerbi/dax/medidas.dax` (+25 medidas: volumetría, tasas, montos, canales, internacional, YoY, ranking).
- **Tema:** `powerbi/tema/tema_fraude.json` (importar desde *Vista → Temas*).
- **Guía paso a paso:** [`docs/guia_power_bi.md`](docs/guia_power_bi.md), con relaciones, visuales y opción de conexión
  directa a SQL Server (`.\SQLEXPRESS` / `FraudAnalytics`).

Power BI Desktop no se puede automatizar por script (requiere interfaz gráfica), por eso se entrega el modelo + guía +
vista previa (`reports/figures/dashboard_preview.png`), no un archivo `.pbix` generado.

---

## 📓 Notebooks

| Notebook | Contenido |
|---|---|
| [`notebooks/01_analisis_exploratorio.ipynb`](notebooks/01_analisis_exploratorio.ipynb) | KPIs, evolución anual/mensual, canal, MCC, montos, región, hora/día, tarjetas, errores, clientes y conclusiones. |
| [`notebooks/02_modelado_fraude.ipynb`](notebooks/02_modelado_fraude.ipynb) | Splits, comparación de modelos, curvas PR/ROC, umbrales, matriz de confusión, importancia y distribución de scores. |

Ambos están **ejecutados con salidas embebidas** y se regeneran con `python scripts/build_notebooks.py`.

---

## ✅ Pruebas y calidad

```powershell
pytest
ruff check src app scripts tests
```

- `tests/test_smoke.py`: integridad de dimensiones (sin `card_number`/`cvv`), coherencia KPIs vs. marts, orden de tasas por
  canal, modelo estrella de Power BI, métricas del modelo, figuras, notebooks y documentación.
- `tests/test_dashboard.py`: ejecuta las cuatro páginas del dashboard con `AppTest` y verifica que no haya excepciones.
- CI en GitHub Actions (`.github/workflows/ci.yml`): instala dependencias, ejecuta Ruff y Pytest en cada push/PR a `main`.
- `ruff` con reglas `E, F, I, UP, B` (línea máxima 115; se ignoran `E501, B007, B905, UP017` por estilo).

---

## 🔐 Datos y reproducibilidad

- **No se versionan** `data/raw/*`, `data/interim/*`, `models/*.joblib`, `.env` ni logs (ver `.gitignore`).
- **Semilla** global `SEED=42`; la muestra de 600.000 no fraude y la muestra de 100.000 hechos son reproducibles.
- **CSV para SQL** en `data/interim/fact_transactions.csv` usa saltos `\n` y comillas mínimas para `BULK INSERT`
  (`ROWTERMINATOR = '0x0a'`) y `LOAD DATA LOCAL INFILE`.
- **Tasas:** todas usan transacciones etiquetadas como denominador; los montos fraudulentos incluyen devoluciones
  (valores negativos).
- Para regenerar el Parquet y los marts tras cambiar `src/etl.py`, borrar `data/interim/` y ejecutar de nuevo
  `python -m src.etl`.

---

## ⚠️ Limitaciones

- Dataset **sintético**: relaciones extremas como Italia/Haití o la desaparición del fraude online en 2019 no deben
  interpretarse como evidencia del mundo real.
- 33% de transacciones sin etiqueta; las tasas asumen que el etiquetado faltante no sesga sistemáticamente el riesgo.
- Fuerte **drift temporal**; el modelo requiere reentrenamiento y monitoreo continuo.
- Sin variables secuenciales (velocidad, historial reciente) ni catálogo de comercios; `card_on_dark_web` es constante.
- El modelo es una herramienta de priorización para revisión manual, no una decisión automática de bloqueo.

---

## 📚 Documentación

| Documento | Contenido |
|---|---|
| [`docs/hallazgos.md`](docs/hallazgos.md) | Resultados de negocio, tablas y recomendaciones. |
| [`docs/metodologia.md`](docs/metodologia.md) | ETL, calidad, split temporal, métricas, SQL y reproducibilidad. |
| [`docs/arquitectura.md`](docs/arquitectura.md) | Diagrama de flujo, etapas y decisiones de diseño. |
| [`docs/diccionario_datos.md`](docs/diccionario_datos.md) | Esquema estrella, columnas, tipos y fórmulas de KPIs. |
| [`docs/guia_power_bi.md`](docs/guia_power_bi.md) | Construcción del tablero en Power BI paso a paso. |
| [`powerbi/README.md`](powerbi/README.md) | Recursos de Power BI. |

---

## 📤 Publicar en GitHub

```powershell
git add .
git commit -m "feat: proyecto end-to-end de analítica de fraude con Streamlit, SQL Server y Power BI"
git branch -M main
git remote add origin https://github.com/TU-USUARIO/fraude-transacciones-tarjeta.git
git push -u origin main
```

El repositorio local puede inicializarse sin remoto; el CI se activa al subirlo a GitHub. Para el badge de Actions,
reemplazar `TU-USUARIO` en el enlace:

```markdown
![CI](../../actions/workflows/ci.yml/badge.svg)
```

---

## 📜 Licencia

Distribuido bajo licencia [MIT](LICENSE). El dataset original pertenece a sus respectivos autores en Kaggle y se usa
con fines educativos y de portafolio.
