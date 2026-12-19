# Fraude en transacciones con tarjeta: análisis con Python, SQL Server y Power BI

Análisis de **13.305.915 transacciones con tarjeta** (dataset sintético de Kaggle, 2010–2019): limpieza y exploración con pandas, consultas en SQL Server y diseño de un tablero en Power BI para responder dónde se concentra el fraude, cómo cambia en el tiempo y qué señales lo acompañan.

![Vista previa del dashboard de fraude](images/13_dashboard_powerbi.png)

> La imagen es una **vista previa de referencia** (no es una captura de Power BI). La guía para armar el tablero está en [`dashboard/guia_dashboard_powerbi.md`](dashboard/guia_dashboard_powerbi.md).

## Objetivo

Responder con datos tres preguntas de negocio:

1. ¿En qué canal, ubicación, categoría de comercio y rango de monto se concentra el fraude?
2. ¿Cómo cambia el fraude en el tiempo y qué señales (errores, hora, cliente, tarjeta) lo acompañan?
3. ¿Se puede priorizar la revisión manual con reglas simples?

Y mostrar un flujo completo de análisis: **limpieza con pandas → consultas en SQL Server → dashboard en Power BI**.

## Herramientas

- **Python 3:** pandas, NumPy y matplotlib
- **SQL Server (Express):** base `FraudAnalytics`; carga con `BULK INSERT`, llaves, índices, CTE y window functions
- **Power BI:** medidas DAX, tema de colores y guía paso a paso del tablero
- **Jupyter Notebook** en Visual Studio Code

## Los datos

- **Dataset:** *Transactions Fraud Datasets* (Kaggle, `computingvictor`), sintético. Cinco archivos:

  | Archivo | Contenido |
  |---|---|
  | `transactions_data.csv` | 13.305.915 transacciones del 2010-01-01 al 2019-10-31 (2019 termina en octubre) |
  | `train_fraud_labels.json` | Etiqueta `Yes`/`No` para 8.914.963 transacciones (67,0%) |
  | `users_data.csv` | 2.000 clientes |
  | `cards_data.csv` | 6.146 tarjetas |
  | `mcc_codes.json` | 109 categorías de comercio (MCC) |

- **Fuente:** https://www.kaggle.com/datasets/computingvictor/transactions-fraud-datasets
- **Limpieza** (detalle en `notebooks/01_limpieza_datos.ipynb`): los montos vienen como texto con `$`; el `zip` viene como decimal (`58523.0`); `merchant_state` mezcla estados de EE. UU. con países; `errors` puede traer varios errores separados por coma; las etiquetas de fraude están en un JSON aparte. De las tarjetas se eliminaron `card_number`, `cvv` (sensibles) y `card_on_dark_web` (constante). Sin duplicados y con integridad referencial completa.
- **Aviso:** el dataset es **sintético**. Sus patrones extremos (por ejemplo, 65% de fraude en Italia o meses con cero fraudes) sirven para practicar y comunicar, no como evidencia del mundo real.
- Los datos originales (`data/raw/`, ~1,4 GB) y los limpios (`data/clean/`) **no se suben al repositorio**: se regeneran con el notebook 01.

## Preguntas y hallazgos

| Pregunta | Hallazgo |
|---|---|
| ¿Cuánto se mueve y cuánto es fraude? | 13.305.915 transacciones por **$571,8 millones**. De las 8,9 millones etiquetadas, **13.332 son fraude (0,15%, 1 de cada 669)** por **$1,47 millones**. Un fraude promedio cuesta **$110,23** frente a **$42,85** de una transacción normal (2,6 veces más). |
| ¿Qué canal es más riesgoso? | **Online: 0,841%** de fraude, 8,5 veces más que chip (0,099%) y 28 veces más que banda (0,029%). Online concentra el **65,8% de los fraudes** con solo el **11,7%** de las transacciones etiquetadas. |
| ¿Dónde ocurre el fraude? | Las transacciones **internacionales** son el 0,7% del total pero tienen **5,58%** de fraude: **Italia** (65,0%) y **Haití** (95,8%). En EE. UU. la tasa es 0,02%. |
| ¿Qué categorías de comercio? | Con al menos 10.000 etiquetadas: **Passenger Railways (2,00%)**, Gardening Supplies (1,28%), Industrial Equipment (1,22%), Digital Goods (1,07%) y Semiconductors (1,05%). En volumen, **Department Stores** aporta 2.251 fraudes (16,9%). |
| ¿Cómo pesa el monto? | La tasa sube con el ticket: **1,63%** en compras de **$1.000 o más** frente a **0,08%** en las de $10–50. Las devoluciones son el 5,0% de las transacciones y restan $67,5 millones. |
| ¿Cuándo ocurre? | En **oleadas**: 39 de 118 meses sin ningún fraude; el pico es **diciembre de 2015** (423 fraudes). Pasó de ser casi todo **online** (2010–2016) a casi todo **internacional** (2017–2019). Por hora, el máximo es a las 10:00–11:00 y el mínimo a las 22:00. |
| ¿Los errores de validación son señal de fraude? | Sí, aunque son raros (1,6% de las transacciones): **Bad CVV 3,40%**, Bad Expiration 1,32% y Bad Card Number 1,13%. |
| ¿Importan el cliente y la tarjeta? | Las diferencias son moderadas: 65+ años 0,171% frente a 25–34 (0,120%); **Debit (Prepaid) 0,225%** y **Discover 0,213%**. |
| ¿Se puede priorizar con reglas simples? | *Online o internacional* marca el **12,4%** de las transacciones etiquetadas y detecta el **90,7%** de los fraudes, pero con precisión de 1,10% (el fraude es raro). Sirve para **priorizar** revisión manual, no como filtro automático. |

### Gráficos

| | |
|---|---|
| ![Fraude mensual](images/01_fraude_mensual.png) | ![Tasa de fraude por canal y ubicación](images/02_fraude_canal_ubicacion.png) |
| ![Categorías con mayor tasa de fraude](images/03_fraude_categorias.png) | ![Tasa de fraude por rango de monto y hora](images/04_fraude_monto_hora.png) |

## Consultas SQL

- [`sql/01_crear_tablas.sql`](sql/01_crear_tablas.sql): crea la base `FraudAnalytics`, carga los seis CSV de `data/clean/` con `BULK INSERT` y agrega llaves primarias, foráneas, un `CHECK` sobre `is_fraud` e índices.
- [`sql/02_consultas.sql`](sql/02_consultas.sql): 23 consultas de negocio organizadas en 7 bloques. La salida completa está en [`sql/resultados_consultas.txt`](sql/resultados_consultas.txt).

| Bloque | Qué responde | Técnicas |
|---|---|---|
| 1. Indicadores generales | volumen, monto, cobertura de etiquetas, tasa de fraude y ticket promedio | agregaciones y `NULL` (sin etiqueta) |
| 2. Tiempo | fraude por año, evolución mensual, ranking de meses, hora y día de la semana | `LAG`, media móvil con `AVG() OVER`, `RANK()`, `DATEFROMPARTS` |
| 3. Canal y ubicación | tasa por canal, tipo de ubicación, países, estados y ciudades | `JOIN`, `CASE`, `SUM() OVER ()` |
| 4. Categorías | top 12 por tasa (≥ 10.000 etiquetadas), top 10 por fraudes y Pareto | `HAVING`, `ROW_NUMBER()`, suma acumulada |
| 5. Monto y errores | tasa por rango de monto y por error de validación | `CASE`, `COALESCE`, `HAVING` |
| 6. Cliente y tarjeta | tipo y marca de tarjeta, edad, cuartil de ingreso, top clientes y comercios | `NTILE(4)`, `RANK()`, joins |
| 7. Reglas simples | transacciones marcadas, recall y precisión de cada regla | CTE + `UNION ALL` |

## Dashboard en Power BI

La carpeta [`dashboard/`](dashboard) tiene la guía completa, 25 medidas DAX comentadas, un tema de colores y la vista previa de la página *Resumen*:

- [`dashboard/guia_dashboard_powerbi.md`](dashboard/guia_dashboard_powerbi.md): modelo, relaciones, columnas necesarias y visuales de las 3 páginas.
- [`dashboard/medidas_dax.txt`](dashboard/medidas_dax.txt): medidas de volumen, fraude, tiempo, participación y ranking.
- [`dashboard/tema_fraude.json`](dashboard/tema_fraude.json): paleta para *Vista → Temas*.

**Nota:** el `.pbix` no se incluye porque Power BI Desktop no estaba instalado en el equipo donde se armó el proyecto. Se construye en 15–20 minutos con la guía y se guarda como `dashboard/dashboard_fraude.pbix`.

## Cómo ejecutarlo

1. Descarga los 5 archivos del dataset desde Kaggle y colócalos en `data/raw/` con sus nombres originales.
2. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```
3. Ejecuta los notebooks en orden (en VS Code, elige el kernel de Python y pulsa **Run All**):
   - `notebooks/01_limpieza_datos.ipynb`: procesa las transacciones por lotes de 1.000.000 de filas y genera los seis CSV de `data/clean/`.
   - `notebooks/02_exploracion_datos.ipynb`: análisis y 4 gráficos en `images/`. Carga las 13,3 millones de filas en memoria, así que conviene tener varios GB de RAM libres.
4. SQL Server (Express). Desde la raíz del proyecto:
   ```bash
   sqlcmd -S .\SQLEXPRESS -E -C -f 65001 -i sql\01_crear_tablas.sql
   sqlcmd -S .\SQLEXPRESS -E -C -d FraudAnalytics -f 65001 -W -s "|" -i sql\02_consultas.sql -o sql\resultados_consultas.txt
   ```
   Si tu proyecto está en otra carpeta, ajusta las rutas de los `BULK INSERT` en `sql/01_crear_tablas.sql`. También puedes ejecutar ambos scripts desde SSMS.
5. Sigue `dashboard/guia_dashboard_powerbi.md` para armar el tablero en Power BI Desktop.

## Limitaciones

- **Dataset sintético:** los patrones extremos (Italia y Haití con 65–96% de fraude, meses sin ningún caso) no deben leerse como evidencia del mundo real.
- **Etiquetas incompletas:** 33,0% de las transacciones no tiene etiqueta; las tasas asumen que eso no sesga el riesgo.
- **Cambio temporal:** la tasa anual y el tipo de fraude cambian mucho entre años; los promedios de todo el período ocultan esas diferencias.
- **Asociación, no causalidad:** que un canal, una categoría o un error se asocien al fraude no significa que lo causen.
- **Montos:** se conservan las devoluciones (monto negativo) y las transacciones de $0.
- **Alcance:** el proyecto describe y prioriza; no entrena un modelo predictivo ni mide el costo de los falsos positivos.

## Estructura del repositorio

```text
├── README.md
├── requirements.txt
├── data/
│   ├── raw/                      # archivos originales de Kaggle (no se suben)
│   └── clean/                    # salidas del notebook 01 (no se suben)
├── notebooks/
│   ├── 01_limpieza_datos.ipynb   # limpieza y carga de catálogos
│   └── 02_exploracion_datos.ipynb
├── sql/
│   ├── 01_crear_tablas.sql       # base, BULK INSERT, llaves e índices
│   ├── 02_consultas.sql          # 23 consultas de negocio
│   └── resultados_consultas.txt  # salida de las consultas
├── dashboard/
│   ├── guia_dashboard_powerbi.md
│   ├── medidas_dax.txt
│   ├── tema_fraude.json
│   └── dashboard_fraude.pbix     # lo generas con la guía
└── images/
    ├── 01_fraude_mensual.png … 04_fraude_monto_hora.png   # los genera el notebook 02
    └── 13_dashboard_powerbi.png  # vista previa de referencia (imagen fija)
```

## Autor

**Edwin Mejia** · [LinkedIn](https://www.linkedin.com/in/edwin-andres-mejia-marin-6a3646368/) · [edwinandresmejiamarin@gmail.com] [edwin.mejia@utp.edu.co]
