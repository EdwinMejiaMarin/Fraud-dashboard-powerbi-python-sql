# Guía de Power BI Desktop

El modelo de Power BI está **preparado para abrirse sin escribir código**: los CSV del modelo estrella, las medidas DAX,
el tema de color y este instructivo están versionados. Power BI Desktop instalado desde Microsoft Store no se puede
automatizar mediante scripts en esta máquina (requiere interfaz gráfica), así que la construcción del `.pbix` es un paso
manual de ~10 minutos que se describe abajo.

## 1. Archivos listos para usar

| Ruta | Contenido |
|---|---|
| `powerbi/modelo_estrella/fact_transacciones_muestra.csv` | 100.000 transacciones etiquetadas (muestra reproducible) con `id`, `txn_date`, `client_id`, `card_id`, `amount`, `use_chip`, `merchant_id`, `merchant_city`, `merchant_state`, `zip`, `mcc`, `errors`, `is_fraud`, `is_labeled`. |
| `powerbi/modelo_estrella/dim_users.csv` | 2.000 clientes con demografía, ingresos, deuda, score y `age_group`. |
| `powerbi/modelo_estrella/dim_cards.csv` | 6.146 tarjetas sin PAN ni CVV (solo `card_last4`). |
| `powerbi/modelo_estrella/dim_mcc.csv` | Catálogo de 109 categorías MCC. |
| `powerbi/modelo_estrella/dim_channel.csv` | Catálogo de canales (`use_chip` → grupo y etiqueta). |
| `powerbi/modelo_estrella/dim_date.csv` | Calendario 2010–2019 con año, trimestre, mes, día, día de semana y fin de semana. |
| `powerbi/modelo_estrella/mart_*.csv` | 13 tablas agregadas listas para graficar sin relaciones. |
| `powerbi/dax/medidas.dax` | +25 medidas DAX (volumetría, tasas, montos, canales, internacional, YoY, ranking). |
| `powerbi/tema/tema_fraude.json` | Tema de colores del proyecto (navy `#0B1F3A`, naranja `#E4572E`, teal `#17BEBB`). |

## 2. Opción A — Modelo estrella desde CSV (recomendada para portafolio)

1. Abrir **Power BI Desktop** → *Obtener datos* → *Texto/CSV*.
2. Cargar `dim_users`, `dim_cards`, `dim_mcc`, `dim_channel`, `dim_date` y `fact_transacciones_muestra` desde
   `powerbi/modelo_estrella/`.
3. En **Modelo**, crear las relaciones (todas de uno a muchos, dirección única desde la dimensión al hecho):
   - `dim_users[id]` → `fact_transacciones_muestra[client_id]`
   - `dim_cards[id]` → `fact_transacciones_muestra[card_id]`
   - `dim_mcc[mcc]` → `fact_transacciones_muestra[mcc]`
   - `dim_channel[use_chip]` → `fact_transacciones_muestra[use_chip]`
   - `dim_date[full_date]` → `fact_transacciones_muestra[txn_date]` (marcar `dim_date` como *tabla de fechas*).
   > Si alguna columna de fecha se importa como texto, usar *Transformar datos* → tipo Fecha/Hora.
4. Ocultar en el panel de campos las columnas técnicas (`client_id`, `card_id`, `mcc`, `zip`, `merchant_id`).
5. *Modelado* → *Nueva tabla* → pegar las medidas de `powerbi/dax/medidas.dax` (una por una o creando la tabla
   `_Medidas` y pegando el bloque). Ajustar el nombre `fact_transactions` por `fact_transacciones_muestra` si se usa
   el CSV de muestra, o mantener `fact_transactions` si se conecta a SQL Server (opción B).
6. *Vista* → *Temas* → *Examinar temas* → seleccionar `powerbi/tema/tema_fraude.json`.

### Visuales sugeridos (2 páginas)

**Página 1 — Resumen ejecutivo**
- 4 tarjetas KPI: `[Total Transacciones]`, `[Transacciones Etiquetadas]`, `[Fraudes]`, `[Tasa de Fraude]`.
- Gráfico de líneas y columnas combinado: `dim_date[year]` en eje, `[Fraudes]` en columnas y `[Tasa de Fraude]` en línea.
- Gráfico de anillos: `dim_channel[channel_label]` por `[Fraudes]`.
- Barras horizontales: `dim_mcc[mcc_description]` (Top 10 por `[Fraudes]`, filtro de etiquetadas ≥ 4.000 o usar marts).
- Segmentaciones: `dim_date[year]`, `dim_channel[channel_label]`.
- Cuadro de texto con la nota: *“Tasas calculadas sobre transacciones etiquetadas (67% del total).”*

**Página 2 — Patrones y riesgo**
- Mapa de calor (matriz con formato condicional) día de semana × hora: usar `mart_fraude_hora_dia.csv`.
- Barras por `merchant_state`/región; barras por rango de monto; barras por tipo de tarjeta.
- Tarjetas: `[Tasa Fraude Online]`, `[Tasa Fraude Presencial]`, `[Tasa Fraude Internacional]`, `[Ticket Promedio Fraude]`.
- Tabla Top 10 `dim_users` por `[Fraudes]` (usar `mart_fraude_cliente.csv` para no exponer datos innecesarios).

## 3. Opción B — Conexión directa a SQL Server (datos completos)

Con la base `FraudAnalytics` ya cargada en `.\SQLEXPRESS`:

1. *Obtener datos* → *SQL Server* → servidor `.\SQLEXPRESS`, base `FraudAnalytics`, modo *Importar* (o *DirectQuery*).
2. Importar `dbo.fact_transactions`, `dbo.dim_users`, `dbo.dim_cards`, `dbo.dim_mcc`, `dbo.dim_channel`, `dbo.dim_date`.
3. Crear las mismas relaciones del punto 2 (las columnas se llaman igual que en el CSV).
4. Pegar las medidas de `powerbi/dax/medidas.dax` tal cual (están escritas para `fact_transactions`).
5. Filtrar `fact_transactions[is_labeled] = 1` solo donde se requieran tasas (las medidas ya lo hacen con `CALCULATE`).

## 4. Notas DAX

- Las medidas de tasas dividen entre transacciones **etiquetadas**, no sobre el total; `[Cobertura de Etiquetas]` muestra
  el 67% de cobertura.
- `SAMEPERIODLASTYEAR` requiere que `dim_date` esté marcada como tabla de fechas y relacionada con `fact_transactions`.
- `[Monto Fraudulento]` puede ser negativo en segmentos con muchas devoluciones: es el comportamiento esperado del dato.
- `[Fraudes Internacionales]` usa `LEN(merchant_state) > 2` porque los estados de EE. UU. son códigos de 2 letras y
  los países tienen nombres más largos.

## 5. Capturas y entrega

- La vista previa estilizada del tablero está en `reports/figures/dashboard_preview.png` (generada con matplotlib;
  no es una captura de Power BI).
- Para publicar en Power BI Service: *Archivo* → *Publicar* → espacio de trabajo; el `.pbix` resultante puede
  versionarse (git LFS opcional) o guardarse fuera del repositorio.
