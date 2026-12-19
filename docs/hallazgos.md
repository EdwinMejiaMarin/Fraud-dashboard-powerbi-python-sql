# Hallazgos del análisis de fraude

> Todos los números salen de `reports/tables/hallazgos.json`, `data/processed/marts/` y `reports/metrics_modelo.json`,
> calculados sobre el dataset sintético de 13.305.915 transacciones (2010-01-01 a 2019-10-31).
> **Las tasas usan como denominador las transacciones etiquetadas** (8.914.963; 67,0% del total).

## 1. Panorama general

| Indicador | Valor |
|---|---:|
| Transacciones totales | 13.305.915 |
| Transacciones etiquetadas | 8.914.963 (67,0%) |
| Fraudes confirmados | 13.332 |
| Tasa de fraude sobre etiquetadas | **0,1495%** (1 de cada 669) |
| Monto total transaccionado | $571.835.522 |
| Monto fraudulento | $1.469.649 |
| % del monto etiquetado que es fraude | 0,3838% |
| Ticket promedio de fraude | **$110,23** vs. $42,85 en no fraude (2,6×) |
| Clientes / tarjetas / comercios activos | 1.219 / 4.071 / 74.831 |

**Lectura:** el fraude es un evento raro pero de alto valor por operación. Cualquier modelo debe priorizar
precisión/recall sobre *accuracy* (predecir “nunca fraude” acierta el 99,85% y no sirve para nada).

## 2. Canal de pago: el factor más fuerte

| Canal | Etiquetadas | Fraudes | Tasa | Monto fraudulento |
|---|---:|---:|---:|---:|
| Online Transaction | 1.043.975 | 8.779 | **0,8409%** | $1.061.612 |
| Chip Transaction | 3.202.776 | 3.176 | 0,0992% | $280.756 |
| Swipe Transaction | 4.668.212 | 1.377 | 0,0295% | $127.280 |

- El **65,85% de los fraudes ocurre online**, aunque online solo representa el 11,7% de las transacciones etiquetadas.
- La tasa online es **14,5× la de chip** y **28,5× la de banda**; la tasa presencial agregada es 0,0578%.
- El ticket promedio de fraude online es $120,93 frente a ~$90 presencial.

## 3. Geografía: el comercio internacional concentra el riesgo

| Región | Etiquetadas | Fraudes | Tasa |
|---|---:|---:|---:|
| Sin estado / no presencial (mayormente online) | 1.047.865 | 8.779 | 0,8378% |
| Internacional (`merchant_state` = país) | 59.512 | 3.319 | **5,577%** |
| EE. UU. (`merchant_state` = código de 2 letras) | 7.807.586 | 1.234 | 0,0158% |

- **Italia** acumula 3.061 fraudes de 4.706 etiquetadas (**65,04%**) y **Haití** 253 de 264 (**95,83%**).
  Son valores extremos propios del dataset sintético; conviene documentarlos, no extrapolarlos.
- Dentro de EE. UU. el estado con más fraudes es **OH (316)**, seguido de CA (127) y TX (76); las tasas estatales
  son ≤0,1%. La señal está en el *país* y en la ausencia de estado (online), no en el estado estadounidense.
- El 24,89% de los fraudes es internacional; solo el 0,67% de las transacciones etiquetadas es internacional.

## 4. Categoría del comercio (MCC)

**Mayor tasa** (≥4.000 etiquetadas):

| MCC | Categoría | Etiquetadas | Fraudes | Tasa |
|---|---|---:|---:|---:|
| 5732 | Electronics Stores | 4.689 | 402 | **8,57%** |
| 5977 | Cosmetic Stores | 4.397 | 74 | 1,68% |
| 7996 | Amusement Parks, Carnivals, Circuses | 7.735 | 123 | 1,59% |
| 5193 | Florists Supplies, Nursery Stock and Flowers | 6.051 | 96 | 1,59% |
| 3389 | Non-Precious Metal Services | 7.003 | 102 | 1,46% |

**Mayor volumen de fraudes:** Department Stores (2.251; tasa 0,71%), Wholesale Clubs (991; 0,25%),
Discount Stores (859; 0,52%), Money Transfer (725; 0,18%) y Drug Stores and Pharmacies (479; 0,09%).
Department Stores sola concentra el **16,9%** de todos los fraudes.

## 5. Monto de la transacción

| Rango (USD) | Etiquetadas | Fraudes | Tasa |
|---|---:|---:|---:|
| Negativo (devolución) | 442.779 | 490 | 0,1107% |
| Cero | 7.193 | 5 | 0,0695% |
| 0–10 | 1.946.171 | 2.122 | 0,1090% |
| 10–25 | 1.735.963 | 1.212 | 0,0698% |
| 25–50 | 1.795.583 | 1.602 | 0,0892% |
| 50–100 | 1.942.760 | 2.819 | 0,1451% |
| 100–250 | 907.657 | 3.513 | 0,3870% |
| 250–500 | 107.869 | 1.213 | **1,1245%** |
| 500+ | 28.988 | 356 | **1,2281%** |

- La tasa crece de forma monotónica con el monto a partir de $10: las transacciones ≥$250 tienen **10×** la tasa global.
- Los montos fraudulentos son mayores (ticket $110 vs. $43), pero hay 7.099 fraudes de monto ≤$100: no se puede filtrar solo por monto.
- Existen 490 fraudes con monto negativo (devoluciones); se conservan y marcan con la bandera `es_devolucion`.

## 6. Evolución temporal y drift

| Año | Transacciones | Etiquetadas | Fraudes | Tasa | % fraudes online |
|---|---:|---:|---:|---:|---:|
| 2010 | 1.240.880 | 831.529 | 2.573 | 0,309% | 90,0% |
| 2011 | 1.290.770 | 863.428 | 37 | 0,004% | 94,6% |
| 2012 | 1.321.672 | 885.421 | 923 | 0,104% | 75,1% |
| 2013 | 1.352.808 | 907.304 | 1.337 | 0,147% | 84,3% |
| 2014 | 1.365.537 | 915.073 | 664 | 0,073% | 84,6% |
| 2015 | 1.388.065 | 930.224 | 2.189 | 0,235% | 85,2% |
| 2016 | 1.392.117 | 932.762 | 2.448 | 0,262% | 85,6% |
| 2017 | 1.399.308 | 937.284 | 172 | 0,018% | **0,0%** |
| 2018 | 1.394.792 | 934.599 | 1.629 | 0,174% | **5,2%** |
| 2019* | 1.159.966 | 777.339 | 1.360 | 0,175% | **0,0%** |

\* 2019 solo llega al 31 de octubre.

- Hay **drift estructural**: 2011 y 2017 tienen una tasa anormalmente baja; 2010 y 2016 son picos.
- El fraude online desaparece por completo en 2017 y 2019 y cae al 5% en 2018; en esos años el fraude se concentra en chip.
  Esto explica por qué el modelo entrenado con años anteriores rinde distinto en 2019 y refuerza la necesidad de reentrenar.
- Estacionalidad horaria: la tasa más alta está alrededor de las **10:00–11:00** (domingo 10:00: 0,436% con 363 fraudes;
  11:00 global: 0,258%) y la más baja de madrugada (0:00–4:00; domingo 0:00: 0 fraudes). El detalle día × hora está
  en `data/processed/marts/mart_fraude_hora_dia.csv` y en `reports/figures/07_heatmap_hora_dia.png`.

## 7. Tarjetas y errores de validación

- **Tipo de tarjeta:** prepaid ≈0,23% (Mastercard Debit Prepaid 1.013/423.555 = 0,239%), crédito ≈0,16%,
  débito ≈0,14%. Discover Credit destaca con 0,213% (479/225.242).
- **Errores reportados en la transacción** (señal muy fuerte aunque poco frecuente):

| Error | Etiquetadas | Fraudes | Tasa |
|---|---:|---:|---:|
| Sin error | 8.773.196 | 12.763 | 0,1455% |
| Bad CVV | 4.091 | 139 | **3,3977%** |
| Bad Expiration | 4.086 | 54 | **1,3216%** |
| Bad Card Number | 5.235 | 59 | **1,1270%** |
| Bad PIN | 21.488 | 112 | 0,5212% |
| Insufficient Balance | 87.686 | 169 | 0,1927% |
| Technical Glitch | 17.776 | 31 | 0,1744% |

  Un `Bad CVV` multiplica la tasa base por **22,7×**. Solo el 0,16% de las transacciones tiene error, pero
  el 3,9% de los fraudes está en esa pequeña fracción.
- `card_on_dark_web` es constante (“No”) en todo el dataset: **no aporta información** y se conserva solo por trazabilidad.

## 8. Modelo de detección

Split temporal: entrenamiento 2010–2017 (610.343 filas: todos los 10.343 fraudes + 600.000 no fraude muestreados);
validación 2018 completa (934.599 filas, 1.629 fraudes) para elegir modelo y umbral; test 2019 (777.339 filas, 1.360 fraudes).

| Modelo | PR-AUC val. | ROC-AUC val. | PR-AUC test | ROC-AUC test | Recall @F1 | Precisión @F1 | F1 test | Umbral (val.) | Alertas test |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Regresión Logística** (elegida) | **0,6477** | 0,9976 | **0,7012** | 0,9986 | 0,7757 | 0,5845 | 0,6667 | 0,9983 | 1.805 (0,232%) |
| HistGradientBoosting | 0,6234 | 0,9981 | 0,6752 | 0,9985 | 0,6824 | 0,6895 | 0,6859 | 0,9799 | 1.346 (0,173%) |

> Valores finales de `reports/metrics_modelo.json`. La selección se hace por **PR-AUC de validación (2018)** y el umbral
> maximiza F1 en validación; el test 2019 no se usa para decidir.

Hallazgos del modelado (figuras 10–15, `reports/tables/`):

- **Desbalanceo extremo:** la línea base de PR-AUC es la prevalencia de test (0,175%); la Regresión Logística alcanza
  **PR-AUC 0,7012** y ROC-AUC 0,9986 en 2019. El umbral importa más que el modelo: con 0,5 el modelo dispara 44.611 alertas
  (5,74% de las transacciones) para capturar los 1.360 fraudes; con el umbral de F1 (0,9983) emite **1.805 alertas
  (0,232%)**, detecta 1.055 fraudes (77,6%) con precisión 58,5%. Con el umbral de recall ≥80% (0,9975) emite 2.231 alertas,
  detecta 1.155 fraudes (84,9%) con precisión 51,8%.
- **Comparación justa:** HistGradientBoosting queda por detrás en PR-AUC de validación (0,6234) y test (0,6752), aunque
  con su umbral propio logra un F1 ligeramente mayor en test (0,6859 vs. 0,6667) a costa de menor recall (68,2%).
  Como el criterio predefinido es PR-AUC de validación, se elige la Regresión Logística; el umbral y el modelo no se
  reajustan con test para evitar fuga de información.
- **Importancia por permutación (caída de PR-AUC en muestra de test):** dominan **estado/país del comercio (0,895)** y
  **categoría MCC (0,200)**; el resto aporta poco marginalmente (devolución 0,003; chip 0,0008; tipo de error 0,0006).
  Monto (−0,004), canal (−0,0003) y día de la semana (−0,0014) tienen contribución marginal nula o negativa porque su
  señal queda absorbida por país y MCC (p. ej. el país explica el fraude online y los comercios de electrónica).
- **Drift temporal:** el patrón online→presencial de 2017–2019 hace que el modelo entrenado con 2010–2017 generalize en
  2018–2019 con tasas distintas por año; se recomienda reentrenar con ventanas recientes y monitorear la distribución de
  canal y país.

## 9. Limitaciones

- El 33% de las transacciones no tiene etiqueta; si el etiquetado no es aleatorio, las tasas pueden estar sesgadas.
- Dataset sintético: las relaciones extremas (Italia/Haití, caída del fraude online en 2019) son artificiales.
- No hay historial secuencial por cliente (velocidad, comercios previos) ni catálogo de comercios, solo `merchant_id`.
- El modelo es de priorización para revisión manual, no un sistema de bloqueo automático.

## 10. Recomendaciones de negocio (basadas en los datos)

1. **Reforzar controles en e-commerce y transacciones internacionales** (3CX: online, país no estadounidense, ticket alto).
2. **Revisar pagos con error de validación** (`Bad CVV`, `Bad Expiration`, `Bad Card Number`) antes de aprobar: concentran
   ~22× la tasa base.
3. **Monitorear Electronics Stores y Department Stores** como categorías prioritarias en reglas antifraude.
4. **Definir umbral según costo de negocio** (cada falso positivo cuesta revisión; cada falso negativo cuesta el monto
   del fraude) y recalibrar el modelo cada año por el drift observado.
