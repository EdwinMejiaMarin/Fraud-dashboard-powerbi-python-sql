# Analítica de Fraude en Transacciones con Tarjeta

**Español** | [English](README.md)

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![SQL Server](https://img.shields.io/badge/SQL%20Server-CC2927?logo=microsoftsqlserver&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-Dashboard-F2C811?logo=powerbi&logoColor=black)
![pandas](https://img.shields.io/badge/pandas-13.3M%20transactions-150458?logo=pandas&logoColor=white)

**Demo en vivo:** [Abrir el dashboard interactivo de analítica de fraude](https://edwinmejiamarin.github.io/Fraud-dashboard-powerbi-python-sql/) — fraude en el tiempo, canal, monto, categoría, país y hora (demo estático en GitHub Pages, sin instalación).

![Dashboard de fraude en Power BI](images/13_dashboard_powerbi.png)

Analítica de fraude end-to-end sobre **13,305,915 transacciones con tarjeta** (2010–2019, dataset sintético de Kaggle): limpieza y exploración en pandas, 23 consultas de negocio en SQL Server y el diseño de un dashboard de tres páginas en **Power BI**. El análisis responde tres preguntas: *¿dónde se concentra el fraude, cómo evoluciona en el tiempo y pueden reglas simples priorizar la revisión manual?*

> **Importante:** este es un **dataset sintético**. Patrones extremos (p. ej., 65% de fraude en Italia o meses con cero fraude) sirven para practicar analítica y comunicar riesgo, **no** como evidencia de tasas reales de fraude.

---

## Problema de negocio y KPIs

Los equipos de fraude no pueden revisar cada transacción, así que el negocio necesita una vista de priorización de riesgo:

| KPI | Por qué importa |
|---|---|
| Tasa de fraude y monto de fraude | Tamaño de la pérdida y cómo se compara con el volumen de transacciones |
| Porcentaje de fraude capturado por una regla | Recall — cuánto fraude atrapa una regla simple de priorización |
| Precisión de una regla | Carga de revisión que genera a los investigadores (baja precisión = fatiga de alertas) |
| Tasa de fraude por canal / geografía / monto / categoría | Dónde enfocar prevención y reglas |
| Patrón temporal | Horarios de personal y monitoreo |

---

## Resultados principales

| Métrica | Resultado |
|---|---:|
| Transacciones / valor total | 13,305,915 / **$571.8M** |
| Transacciones etiquetadas | 8,914,963 (**67.0%**) |
| Transacciones fraudulentas | **13,332 (0.1495%, ~1 de cada 669)** |
| Valor del fraude | **$1.47M** |
| Ticket promedio fraudulento vs legítimo | **$110.23 vs $42.85** (2.6x) |
| Tasa de fraude online | **0.841%** — 8.5x chip (0.099%) y 28x swipe (0.029%); **65.8%** de todo el fraude con 11.7% de las transacciones etiquetadas |
| Tasa de fraude internacional | **5.58%** vs 0.016% en EE. UU. |
| Tasa de fraude en tickets ≥ $1,000 | **1.63%** vs 0.08% en $10–50 |
| Tasa de fraude con CVV inválido | **3.40%** (los errores ocurren en solo ~1.6% de las transacciones) |
| Regla simple de priorización: *Online O Internacional* | Marca **12.4%** de las transacciones etiquetadas, captura **90.7%** del fraude, precisión **1.10%** |
| Valor de las reglas | Útil para **priorizar** revisión manual, no para rechazar automáticamente |

---

## Hallazgos clave

- **El canal es la señal más fuerte.** Las transacciones online concentran el fraude (tasa 0.841%; 65.8% de los casos). Chip y swipe son mucho más seguros.
- **Las transacciones internacionales son raras pero de alto riesgo.** Son ~0.7% del volumen etiquetado con una tasa de fraude de 5.58%; Italia (65.0%) y Haití (95.8%) muestran tasas extremas en estos datos sintéticos. La tasa de EE. UU. es 0.02%.
- **El monto del ticket importa.** La tasa de fraude aumenta con el monto: 1.63% para ≥$1,000 vs 0.08% para $10–50. Las devoluciones (`amount < 0`) son 5.0% de las filas y representan -$67.5M.
- **Las categorías de comercio difieren.** Con al menos 10,000 transacciones etiquetadas, las tasas más altas son **Passenger Railways (2.00%)**, Gardening Supplies (1.28%), Industrial Equipment (1.22%), Digital Goods (1.07%) y Semiconductors (1.05%). En volumen absoluto, **Department Stores** aporta 2,251 fraudes (16.9% del total).
- **El fraude se mueve en oleadas.** 39 de 118 meses tienen cero fraude; el pico es **diciembre 2015 (423 fraudes)**. El fraude pasa de mayormente online (2010–2016) a mayormente internacional (2017–2019). Por hora, el pico es 10:00–11:00 y el mínimo 22:00.
- **Los errores de validación son una señal secundaria útil:** Bad CVV 3.40%, Bad Expiration 1.32%, Bad Card Number 1.13%.
- **Las diferencias por cliente/tarjeta son moderadas:** edad 65+ 0.171% vs 25–34 0.120%; Debit (Prepaid) 0.225% y Discover 0.213%.

![Tasa de fraude por canal y ubicación](images/02_fraude_canal_ubicacion.png)

| | |
|---|---|
| ![Fraude mensual](images/01_fraude_mensual.png) | ![Tasa de fraude por categoría](images/03_fraude_categorias.png) |
| ![Tasa de fraude por monto y hora](images/04_fraude_monto_hora.png) | |

---

## Recomendaciones

1. **Usar una cola de revisión en capas:** primera prioridad = online o internacional; luego priorizar tickets altos, Department Stores, Passenger Railways y transacciones con errores de validación. Con una precisión de 1.1%, la regla simple debe dirigir casos a revisores en lugar de bloquear clientes.
2. **Agregar reglas de validación donde son baratas:** reintento/autenticación reforzada ante eventos Bad CVV y Bad Expiration; investigar por qué esos errores tienen una tasa de fraude mucho mayor.
3. **Programar operaciones de riesgo en los picos:** diciembre y la ventana de 10:00–11:00; reducir monitoreo en horas de bajo fraude (22:00).
4. **Monitorear la mezcla canal/geografía:** el cambio de fraude online a internacional es señal para reajustar reglas regularmente, no un conjunto fijo.
5. **No tratar las tasas sintéticas como tasas base reales.** Reestimar umbrales y pérdidas esperadas con datos de producción antes de cualquier decisión financiera.

---

## Limitaciones y siguientes pasos

- **Datos sintéticos**, con patrones y ceros artificiales; los resultados demuestran el método, no el comportamiento real del fraude.
- **Desbalance de clases y etiquetas parciales:** solo 67% de las transacciones tienen etiqueta; el fraude es 0.15% de las filas etiquetadas, así que la accuracy es una métrica engañosa y la precisión con pocas alertas es la restricción clave. Aún no se entrenó un modelo supervisado.
- **Dependencia temporal:** los patrones de fraude cambian entre periodos; splits aleatorios filtrarían información — un modelo futuro necesita validación basada en tiempo.
- **Sin identidad real de cliente/comercio, dispositivo ni resultados de contracargo**, así que el análisis de causa raíz es limitado.
- **Siguientes pasos:** construir un modelo supervisado (p. ej., gradient boosting) con validación temporal, ajustar umbrales según capacidad de investigadores y costo de pérdidas, agregar explicación SHAP, monitoreo de drift y actualización de Power BI desde el Parquet limpio (excluido de Git por tamaño).

---

## Datos y limpieza

**Fuente:** [Transactions Fraud Datasets — Kaggle](https://www.kaggle.com/datasets/computingvictor/transactions-fraud-datasets) (`computingvictor`, sintético).

| Archivo | Contenido |
|---|---|
| `transactions_data.csv` | 13,305,915 transacciones, 2010-01-01 a 2019-10-31 |
| `train_fraud_labels.json` | Etiquetas `Yes`/`No` para 8,914,963 transacciones (67.0%) |
| `users_data.csv` | 2,000 clientes |
| `cards_data.csv` | 6,146 tarjetas |
| `mcc_codes.json` | 109 categorías de comercio |

Limpieza en `notebooks/01_limpieza_datos.ipynb`: los montos vienen como texto con `$`; `zip` llega como decimal (`58523.0`); `merchant_state` mezcla estados de EE. UU. y países; `errors` puede contener varios valores separados por comas; las etiquetas de fraude están en un JSON aparte. Se eliminaron columnas sensibles (`card_number`, `cvv`) y la constante `card_on_dark_web`. No se encontraron duplicados ni problemas de integridad referencial.

**Archivos excluidos por tamaño (límite de 100 MB de GitHub):** los datos crudos (`data/raw/`, ~1.4 GB) y las tablas limpias pesadas (`data/clean/transactions_clean.csv` / `.parquet`) se regeneran con el notebook de limpieza. Las tablas de dimensión pequeñas (`cards_clean.csv`, `channels.csv`, `dates.csv`, `mcc_codes.csv`, `users_clean.csv`) están incluidas en `data/clean/`.

---

## SQL Server

- [`sql/01_crear_tablas.sql`](sql/01_crear_tablas.sql): crea `FraudAnalytics`, carga masivamente los seis CSV limpios con `BULK INSERT`, agrega claves primarias/foráneas, un `CHECK` sobre `is_fraud` e índices.
- [`sql/02_consultas.sql`](sql/02_consultas.sql): 23 consultas de negocio en siete bloques. Salida completa en [`sql/resultados_consultas.txt`](sql/resultados_consultas.txt).

| Bloque | Responde | Técnicas |
|---|---|---|
| 1. KPIs principales | Volumen, valor, cobertura de etiquetas, tasa de fraude, ticket promedio | agregaciones, manejo de `NULL` |
| 2. Tiempo | Fraude por año, mes, hora, día de semana; ranking | `LAG`, media móvil `AVG() OVER`, `RANK()`, `DATEFROMPARTS` |
| 3. Canal y ubicación | Tasas por canal, tipo de ubicación, país, estado, ciudad | `JOIN`, `CASE`, `SUM() OVER ()` |
| 4. Categorías | Top 12 tasas (≥10,000 etiquetadas), top 10 por conteo, Pareto | `HAVING`, `ROW_NUMBER()`, suma acumulada |
| 5. Monto y errores | Tasa por tramo de monto y error de validación | `CASE`, `COALESCE`, `HAVING` |
| 6. Cliente y tarjeta | Tipo/marca de tarjeta, edad, cuartil de ingreso, top clientes/comercios | `NTILE(4)`, `RANK()`, joins |
| 7. Reglas simples | Transacciones marcadas, recall y precisión por regla | CTEs + `UNION ALL` |

---

## Dashboard de Power BI

La carpeta [`dashboard/`](dashboard) contiene la guía completa de construcción, medidas DAX comentadas y tema de color:

- [`dashboard/guia_dashboard_powerbi.md`](dashboard/guia_dashboard_powerbi.md) — modelo, relaciones, columnas necesarias y visuales para las tres páginas.
- [`dashboard/medidas_dax.txt`](dashboard/medidas_dax.txt) — medidas de volumen, fraude, tiempo, participación y ranking.
- [`dashboard/tema_fraude.json`](dashboard/tema_fraude.json) — paleta para *View → Themes*.

> `dashboard/Fraud_Dashboard.pbix` (340 MB con las transacciones embebidas) **no está incluido** porque supera el límite de 100 MB por archivo de GitHub. Reconstruirlo con la guía después de generar los datos limpios.

---

## Estructura del repositorio

```text
.
├── notebooks/
│   ├── 01_limpieza_datos.ipynb
│   └── 02_exploracion_datos.ipynb
├── dashboard/
│   ├── guia_dashboard_powerbi.md
│   ├── medidas_dax.txt
│   └── tema_fraude.json
├── data/
│   ├── raw/       (no versionado — archivos de Kaggle)
│   └── clean/     (solo tablas de dimensión)
├── sql/
│   ├── 01_crear_tablas.sql
│   ├── 02_consultas.sql
│   └── resultados_consultas.txt
├── images/
│   ├── 01_fraude_mensual.png
│   ├── 02_fraude_canal_ubicacion.png
│   ├── 03_fraude_categorias.png
│   ├── 04_fraude_monto_hora.png
│   └── 13_dashboard_powerbi.png
├── requirements.txt
└── README.md
```

## Cómo ejecutar

1. Descargar los cinco archivos de Kaggle en `data/raw/` usando sus nombres originales.
2. Instalar dependencias:

   ```bash
   pip install -r requirements.txt
   ```

3. Ejecutar `01_limpieza_datos.ipynb` primero y luego `02_exploracion_datos.ipynb`. Abrirlos desde la carpeta `notebooks/` (los notebooks usan rutas relativas `../data` y `../images`). El archivo pesado `transactions_clean.parquet` se escribe en `data/clean/`.
4. SQL Server opcional: ejecutar `sql/01_crear_tablas.sql` (actualizar las rutas de archivo a tu carpeta local `data/clean/`) y luego `sql/02_consultas.sql`.
5. Power BI opcional: seguir `dashboard/guia_dashboard_powerbi.md`.

## Stack

Python (pandas, NumPy, matplotlib) · Jupyter Notebook · SQL Server Express / SSMS · Power BI (DAX, Power Query)

## Autor

**Edwin Mejía** — [@EdwinMejiaMarin](https://github.com/EdwinMejiaMarin) · [LinkedIn](https://www.linkedin.com/in/edwin-andres-mejia-marin-6a3646368/)
