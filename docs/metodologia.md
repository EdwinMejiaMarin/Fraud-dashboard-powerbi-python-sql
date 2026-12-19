# Metodología y reproducibilidad

## 1. Origen de los datos

- **Dataset:** *Fraud Detection* (Kaggle, archivo `archive.zip`). Datos **sintéticos** con fines educativos:
  13.305.915 transacciones de tarjetas entre 2010-01-01 y 2019-10-31, 2.000 usuarios, 6.146 tarjetas y 109 códigos MCC.
- **Etiquetas:** solo 8.914.963 transacciones (67,0%) tienen etiqueta de fraude en `train_fraud_labels.json`.
- **Datos sensibles:** `card_number` y `cvv` existen en la fuente pero se **excluyen** de todos los productos del
  repositorio (se conservan solo `card_last4`). El dataset es sintético, pero se aplica igualmente la minimización de datos.

### Limitaciones del origen
- Los archivos crudos (~1,4 GB) no se versionan; cualquiera puede reproducirlos desde Kaggle (ver README).
- El dataset original ya no está disponible en Kaggle; los archivos locales son la copia de trabajo.

## 2. ETL (`src/etl.py`)

1. **Lectura y tipado** con Python/DuckDB de transacciones, usuarios, tarjetas, MCC y etiquetas JSON.
2. **Limpieza:** `$` y comas a valores numéricos; fechas a `TIMESTAMP`; `merchant_state` vacío → NULL;
   join de etiquetas por `id`; `is_fraud = NULL` cuando `is_labeled = 0`.
3. **Dimensiones:** `dim_users` (con `age_group`, `debt_to_income`), `dim_cards` (sin PAN/CVV), `dim_mcc`, `dim_date`,
   `dim_channel`.
4. **Hechos:** `data/interim/fact_transactions.csv` (1,2 GB, LF, sin comillas innecesarias) para carga masiva SQL;
   `data/interim/transactions_clean.parquet` para análisis y modelado.
5. **Marts agregados** (`data/processed/marts/`): KPIs, anual, mensual, canal, canal-año, MCC, estado/región, hora-día,
   monto, tarjeta, errores, demografía y clientes. Copiados también a `powerbi/modelo_estrella/` junto con una muestra
   aleatoria reproducible de 100.000 hechos etiquetados.

**Regla de tasas:** `tasa = fraudes / transacciones_etiquetadas`. Los montos fraudulentos incluyen valores negativos
(devoluciones) y se reportan tal cual; por eso el monto fraudulento en devoluciones es negativo.

## 3. Calidad e integridad (`reports/tables/calidad_datos.csv`)

- 0 IDs duplicados; fechas entre 2010-01-01 00:01 y 2019-10-31 23:59.
- 660.049 transacciones (4,96%) con monto negativo (devoluciones/ajustes); 490 son fraude.
- 1.563.700 transacciones sin estado del comercio (coincide casi por completo con el canal online + 3.890 chip).
- 1.652.706 sin código postal; 211.393 con error reportado.
- En SQL Server se impone `CK_fact_etiqueta_coherente` y las FK `client_id`, `card_id`, `mcc`, `use_chip`.

## 4. Análisis exploratorio (`src/analytics.py`)

Genera 9 figuras en `reports/figures/` y `reports/tables/hallazgos.json` usando los marts (no reescanea 13M de filas).
Cada figura se diseñó con la paleta del proyecto (navy/orange/teal) y títulos en español.

## 5. Modelado (`src/model.py`)

- **Split temporal:** 2010–2017 train (todos los fraudes + 600.000 no fraude muestreados con semilla 42);
  2018 validación completa (934.599 filas, 1.629 fraudes); 2019 test completo (777.339 filas, 1.360 fraudes).
- **Features (23):** monto, hora, día de la semana, mes, fin de semana, devolución, error reportado, tipo de error,
  canal, estado/país, MCC, marca/tipo de tarjeta, chip, tarjetas emitidas, límite de crédito, antigüedad de tarjeta,
  edad, ingreso anual, deuda total, puntaje de crédito, deuda/ingreso y número de tarjetas del cliente.
- **Modelos:**
  - *Regresión Logística* con `class_weight='balanced'`, imputación mediana, escalado y one-hot (baseline).
  - *HistGradientBoostingClassifier* con `class_weight='balanced'`, soporte nativo de categóricas, early stopping.
- **Selección:** mayor **PR-AUC (average precision)** en validación 2018; el umbral recomendado maximiza F1 en validación.
  Se reporta además el umbral que logra recall ≥ 80% en validación. El test 2019 no se usa para ninguna decisión.
- **Métricas:** ROC-AUC, PR-AUC, precisión, recall, F1, accuracy, matriz de confusión, alertas y tasa de alerta.
- **Importancia:** permutación (`scoring='average_precision'`, 3 repeticiones) sobre muestra estratificada de test
  (todos los fraudes de test + 25.000 no fraude).
- **Artefactos:** modelo entrenado en `models/fraude_mejor.joblib` (ignorado por Git); métricas en
  `reports/metrics_modelo.json`; tablas en `reports/tables/`; figuras 10–15.

## 6. SQL Server y MySQL

- **SQL Server** (`src/load_sqlserver.py`): `sqlcmd -E -C` sobre `.\SQLEXPRESS`; `01_schema.sql` crea BD y tablas;
  `02_load_bulk.sql` carga dims y hechos con `BULK INSERT` + `FORMAT='CSV'`/`ROWTERMINATOR='0x0a'`;
  `03_indexes_constraints.sql` crea PK, CHECK, FK e índices (incluido el filtrado de fraude);
  `04_consultas_analiticas.sql` ejecuta 8 consultas de negocio cuya salida se guarda en `reports/sql/consultas_sqlserver.txt`.
- **MySQL** (`sql/mysql/01..04` + `src/load_mysql.py`): esquema equivalente con InnoDB/utf8mb4, `LOAD DATA LOCAL INFILE`
  y `SET GLOBAL local_infile=1`. Requiere credenciales en `.env` (ver `.env.example`).

## 7. Visualización

- **Streamlit** (`app/dashboard.py`): lee los marts y `metrics_modelo.json`; cuatro páginas (resumen, patrones, modelo,
  metodología).
- **Power BI:** modelo estrella con `fact_transacciones_muestra.csv` (100k) o conexión directa a SQL Server
  (`FraudAnalytics`), medidas DAX en `powerbi/dax/medidas.dax`, tema en `powerbi/tema/tema_fraude.json` y guía en
  `docs/guia_power_bi.md`.

## 8. Reproducibilidad

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
# copiar datos de Kaggle en data/raw/
python -m src.etl
python -m src.analytics
python -m src.model
python -m src.load_sqlserver
python -m src.load_mysql        # requiere .env con MYSQL_PASSWORD
streamlit run app/dashboard.py
pytest
ruff check src app tests
```

Semilla global `SEED=42`. Los notebooks de `notebooks/` se ejecutan con `nbclient` y muestran salidas embebidas.
