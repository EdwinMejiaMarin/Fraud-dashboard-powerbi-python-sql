# Arquitectura y flujo del proyecto

## Visión general

```mermaid
flowchart LR
    subgraph RAW["data/raw (1,4 GB, no versionado)"]
        T[transactions_data.csv<br/>13,3M filas]
        U[users_data.csv<br/>2.000 filas]
        C[cards_data.csv<br/>6.146 filas]
        M[mcc_codes.json<br/>109 códigos]
        L[train_fraud_labels.json<br/>8,9M etiquetas]
    end

    subgraph ETL["src/etl.py · Python + DuckDB"]
        B[Limpieza y tipado]
        P[Parquet limpio + CSV para SQL]
        D[Dimensiones y marts agregados]
    end

    subgraph DW["Data Warehouse SQL"]
        SS[(SQL Server Express<br/>FraudAnalytics<br/>13,3M hechos + star schema)]
        MY[(MySQL<br/>fraud_analytics<br/>scripts equivalentes)]
    end

    subgraph BI["Consumo y visualización"]
        ST[Streamlit<br/>app/dashboard.py]
        PB[Power BI<br/>modelo estrella + DAX + tema]
        SQ[Consultas SQL<br/>reports/sql/consultas_sqlserver.txt]
    end

    subgraph ML["src/model.py · scikit-learn"]
        MD[Regresión Logística<br/>e HistGradientBoosting]
        MR[metrics_modelo.json<br/>figuras y tablas]
    end

    T --> ETL
    U --> ETL
    C --> ETL
    M --> ETL
    L --> ETL
    ETL --> P --> SS
    ETL --> P --> MY
    ETL --> D --> ST
    ETL --> D --> PB
    SS --> PB
    SS --> SQ
    P --> ML --> MR --> ST
    ETL --> D --> PB
```

## Etapas del pipeline

| Etapa | Comando | Entrada | Salida | Duración aprox. |
|---|---|---|---|---|
| 1. ETL + marts | `python -m src.etl` | `data/raw/*` | `data/interim/transactions_clean.parquet`, `data/interim/fact_transactions.csv`, `data/processed/dim_*.csv`, `data/processed/marts/*.csv`, `powerbi/modelo_estrella/*.csv` | 1–2 min (la primera vez; después ~15 s con caché) |
| 2. Figuras EDA | `python -m src.analytics` | marts | `reports/figures/01..09*.png`, `reports/tables/hallazgos.json` | ~8 s |
| 3. Modelo | `python -m src.model` | parquet limpio + dims | `reports/metrics_modelo.json`, `reports/tables/*modelo*.csv`, `reports/figures/10..15*.png`, `models/*.joblib` | ~3 min |
| 4. SQL Server | `python -m src.load_sqlserver` | dims + CSV hechos | Base `FraudAnalytics` (star schema + índices + consultas) | ~5 min la carga completa |
| 5. MySQL (opcional) | `python -m src.load_mysql` | dims + CSV hechos | Base `fraud_analytics` | ~5–10 min |
| 6. Dashboard | `streamlit run app/dashboard.py` | marts + métricas | App web interactiva | — |

## Decisiones de diseño

- **DuckDB para el ETL:** procesa 13,3M de filas y 1,25 GB en segundos, sin necesidad de levantar un clúster. Genera Parquet comprimido (≈190 MB) y CSV listo para `BULK INSERT` / `LOAD DATA`.
- **Separación raw / interim / processed:** los datos crudos y el CSV masivo están en `.gitignore`; el repositorio solo versiona dimensiones, marts pequeños, muestra de 100.000 hechos y resultados.
- **Star schema en SQL Server:** la tabla de hechos se carga como heap y luego se crean PK, índices y FK (`03_indexes_constraints.sql`), reduciendo el tiempo de carga masiva. Se añade un índice filtrado de fraudes para consultas analíticas.
- **Marts para BI:** agregados pequeños y reutilizables por Streamlit, Power BI y notebooks; evitan escanear 13M de filas en cada visual.
- **Doble motor SQL:** SQL Server se carga y valida en esta máquina; MySQL tiene scripts equivalentes y un loader en Python (`pymysql`) listo para ejecutar con credenciales.
- **Modelado con split temporal:** reproducible y sin fuga de información; muestra los efectos reales del drift temporal del dataset.

## Estructura del repositorio

```text
.
├── .github/workflows/ci.yml       # CI: ruff + pytest
├── app/dashboard.py               # Dashboard Streamlit (4 páginas)
├── data/
│   ├── raw/                       # (ignorado) dataset original
│   ├── interim/                   # (ignorado) parquet y CSV de carga
│   └── processed/                 # dimensiones y marts versionados
├── docs/                          # arquitectura, metodología, hallazgos, guías
├── notebooks/                     # notebooks ejecutados (EDA y modelo)
├── powerbi/
│   ├── dax/medidas.dax            # +25 medidas DAX
│   ├── modelo_estrella/           # CSV listos para Power BI + muestra de hechos
│   ├── tema/tema_fraude.json      # tema de colores
│   └── README.md
├── reports/
│   ├── figures/                   # PNG del EDA y del modelo
│   ├── tables/                    # CSV/JSON de resultados
│   ├── sql/                       # salida de consultas SQL Server
│   └── metrics_modelo.json
├── sql/
│   ├── sqlserver/01..04           # esquema, bulk load, índices, consultas
│   └── mysql/01..04               # equivalentes MySQL
├── src/
│   ├── config.py                  # rutas y variables de entorno
│   ├── etl.py                     # pipeline de datos
│   ├── analytics.py               # figuras EDA y hallazgos
│   ├── model.py                   # entrenamiento y evaluación
│   ├── load_sqlserver.py          # orquestador sqlcmd
│   └── load_mysql.py              # cargador PyMySQL
└── tests/test_smoke.py            # pruebas de integridad
```
