# Diccionario de datos

## 1. Archivos fuente (`data/raw/`, no versionados)

| Archivo | Filas | Descripción |
|---|---:|---|
| `transactions_data.csv` | 13.305.915 | Transacciones individuales del periodo 2010-01-01 a 2019-10-31. |
| `train_fraud_labels.json` | 8.914.963 | Etiquetas `Yes`/`No` por `id` de transacción (≈67% de las transacciones). |
| `users_data.csv` | 2.000 | Datos demográficos y financieros de clientes. |
| `cards_data.csv` | 6.146 | Tarjetas asociadas a clientes (se excluyen PAN y CVV en el repositorio). |
| `mcc_codes.json` | 109 | Catálogo de códigos MCC (Merchant Category Code). |

> Los archivos crudos pesan ≈1,4 GB y no se incluyen en GitHub (ver `.gitignore`). El pipeline `src/etl.py` genera todo lo necesario a partir de ellos.

---

## 2. Modelo estrella (tablas SQL Server / MySQL / Power BI)

### `dim_users` — clientes

| Columna | Tipo | Descripción |
|---|---|---|
| `id` | INT (PK) | Identificador del cliente. |
| `current_age` | TINYINT | Edad actual del cliente. |
| `retirement_age` | TINYINT | Edad de jubilación. |
| `birth_year`, `birth_month` | SMALLINT, TINYINT | Año y mes de nacimiento. |
| `gender` | VARCHAR(10) | Género (`Male` / `Female`). |
| `address`, `latitude`, `longitude` | VARCHAR, DECIMAL | Dirección y coordenadas. |
| `per_capita_income`, `yearly_income`, `total_debt` | DECIMAL | Ingresos y deuda (USD, limpiados de `$` y comas). |
| `credit_score` | SMALLINT | Puntaje de crédito (480–850). |
| `num_credit_cards` | TINYINT | Número de tarjetas del cliente. |
| `debt_to_income` | DECIMAL(10,4) | `total_debt / yearly_income` calculado en el ETL. |
| `age_group` | VARCHAR(10) | Grupo de edad: `18-29`, `30-44`, `45-59`, `60-74`, `75+`. |

### `dim_cards` — tarjetas

| Columna | Tipo | Descripción |
|---|---|---|
| `id` | INT (PK) | Identificador de la tarjeta. |
| `client_id` | INT | Cliente propietario (FK lógica a `dim_users.id`). |
| `card_brand` | VARCHAR(20) | Visa, Mastercard, Amex, Discover. |
| `card_type` | VARCHAR(30) | Debit, Credit, Debit (Prepaid). |
| `card_last4` | CHAR(4) | Últimos 4 dígitos (el PAN completo fue descartado). |
| `expires` | VARCHAR(7) | Fecha de vencimiento `MM/YYYY` (texto original). |
| `has_chip` | BIT | 1 si la tarjeta tiene chip. |
| `num_cards_issued` | TINYINT | Tarjetas emitidas para esa cuenta. |
| `credit_limit` | DECIMAL(12,2) | Límite de crédito (USD). |
| `acct_open_date` | DATE | Fecha de apertura (primer día del mes). |
| `acct_open_year` | SMALLINT | Año de apertura. |
| `year_pin_last_changed` | SMALLINT | Año del último cambio de PIN. |
| `card_on_dark_web` | BIT | Indicador de tarjeta en la dark web (en este dataset siempre 0). |

### `dim_mcc` — categorías de comercio

| Columna | Tipo | Descripción |
|---|---|---|
| `mcc` | INT (PK) | Código de categoría del comercio. |
| `mcc_description` | VARCHAR(200) | Descripción de la categoría. |

### `dim_channel` — canales de pago

| Columna | Tipo | Descripción |
|---|---|---|
| `use_chip` | VARCHAR(30) (PK) | Canal original: `Swipe Transaction`, `Chip Transaction`, `Online Transaction`. |
| `channel_group` | VARCHAR(20) | `Presencial` u `Online`. |
| `channel_label` | VARCHAR(40) | Etiqueta legible: `Presencial - Banda`, `Presencial - Chip`, `Online`. |

### `dim_date` — calendario

| Columna | Tipo | Descripción |
|---|---|---|
| `full_date` | DATE (PK) | Fecha (2010-01-01 a 2019-12-31). |
| `year`, `quarter`, `month`, `day` | enteros | Componentes de fecha. |
| `month_name`, `day_name` | VARCHAR | Nombres en español. |
| `day_of_week` | TINYINT | 1 = lunes … 7 = domingo. |
| `is_weekend` | BIT | 1 si sábado o domingo. |

### `fact_transactions` — hechos

| Columna | Tipo | Descripción |
|---|---|---|
| `id` | BIGINT (PK) | Identificador único de la transacción. |
| `txn_date` | DATETIME2 / DATETIME | Fecha y hora de la transacción. |
| `client_id` | INT (FK) | Cliente que realiza la transacción. |
| `card_id` | INT (FK) | Tarjeta usada. |
| `amount` | DECIMAL(12,2) | Monto en USD (negativo = devolución/ajuste). |
| `use_chip` | VARCHAR(30) (FK) | Canal de pago. |
| `merchant_id` | INT | Identificador del comercio (no hay tabla de comercios, solo id). |
| `merchant_city` | VARCHAR(100) | Ciudad del comercio. |
| `merchant_state` | VARCHAR(50) | Código de estado de EE. UU., país (internacional) o NULL. |
| `zip` | INT | Código postal del comercio (NULL en transacciones sin estado). |
| `mcc` | INT (FK) | Categoría del comercio. |
| `errors` | VARCHAR(100) | Errores reportados separados por coma (`Bad CVV`, `Bad PIN`, etc.) o NULL. |
| `is_fraud` | BIT NULL | 1 = fraude, 0 = no fraude, NULL = sin etiqueta. |
| `is_labeled` | BIT | 1 si la transacción tiene etiqueta en `train_fraud_labels.json`. |

> **Regla de integridad:** `CK_fact_etiqueta_coherente` exige que `is_fraud` sea NULL solo cuando `is_labeled = 0` y no nulo cuando `is_labeled = 1`. Además hay FK de `client_id`, `card_id`, `mcc` y `use_chip` hacia sus dimensiones.

---

## 3. Marts agregados (`data/processed/marts/` y `powerbi/modelo_estrella/`)

| Archivo | Granularidad | Columnas principales |
|---|---|---|
| `mart_kpis.csv` | 1 fila | KPIs globales (volumen, fraude, montos, cobertura, tasas online/presencial/internacional). |
| `mart_fraude_anual.csv` | Año | `anio`, `transacciones`, `etiquetadas`, `fraudes`, `tasa_fraude_pct`, montos, ticket. |
| `mart_fraude_mensual.csv` | Año-mes | `periodo`, `etiquetadas`, `fraudes`, `tasa_fraude_pct`, `monto_fraudulento`. |
| `mart_fraude_canal.csv` | Canal | `canal`, `grupo_canal`, `canal_etiqueta`, tasas y montos. |
| `mart_fraude_canal_anual.csv` | Año × canal | Igual al anterior pero por año. |
| `mart_fraude_mcc.csv` | MCC | `mcc`, `categoria`, `etiquetadas`, `fraudes`, `tasa_fraude_pct`. |
| `mart_fraude_estado.csv` | Estado/país | `estado`, `region` (`EE. UU.`, `Internacional`, `Sin estado / no presencial`), métricas. |
| `mart_fraude_hora_dia.csv` | Día × hora | `hora`, `dia_semana`, `dia_nombre`, métricas. |
| `mart_fraude_monto.csv` | Rango de monto | `orden`, `rango_monto`, métricas. |
| `mart_fraude_tarjeta.csv` | Marca × tipo × chip | `marca`, `tipo_tarjeta`, `tiene_chip`, métricas. |
| `mart_fraude_errores.csv` | Texto de error | `error`, métricas. |
| `mart_fraude_demografia.csv` | Grupo de edad × género | `grupo_edad`, `genero`, métricas. |
| `mart_fraude_cliente.csv` | Cliente | Atributos del cliente + métricas de fraude. |

Todas las tasas usan como denominador **transacciones etiquetadas** (`is_labeled = 1`). Los montos fraudulentos incluyen devoluciones (valores negativos) cuando aplica.

---

## 4. Definiciones de KPIs

| KPI | Fórmula |
|---|---|
| Cobertura de etiquetas | `transacciones_etiquetadas / total_transacciones` |
| Tasa de fraude | `fraudes / transacciones_etiquetadas` |
| Tasa de fraude por monto | `monto_fraudulento / monto_etiquetado` |
| Ticket promedio de fraude | `monto_fraudulento / fraudes` |
| % fraudes online | `fraudes_online / fraudes` |
| Tasa de fraude online | `fraudes_online / transacciones_etiquetadas_online` |
| Tasa de fraude internacional | `fraudes_internacionales / etiquetadas_internacionales` |
| Fraude internacional | `merchant_state` no nulo y con longitud > 2 (no es código de estado de EE. UU.) |

---

## 5. Archivos derivados de analítica

| Archivo | Descripción |
|---|---|
| `reports/metrics_modelo.json` | Métricas completas de los modelos, umbrales, features e importancia. |
| `reports/tables/calidad_datos.csv` | Chequeos de calidad e integridad. |
| `reports/tables/hallazgos.json` | Resumen numérico de hallazgos usado en la documentación. |
| `reports/tables/comparacion_modelos.csv` | Comparación Regresión Logística vs. HistGradientBoosting. |
| `reports/tables/umbrales_modelo.csv` | Matriz de confusión y métricas por umbral en test. |
| `reports/tables/importancia_variables.csv` | Importancia por permutación. |
| `reports/tables/distribucion_scores.csv` | Histograma de scores por clase en test. |
| `reports/figures/*.png` | Figuras del EDA y del modelo. |
