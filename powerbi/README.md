# Power BI — Tablero de fraude

Esta carpeta tiene todo listo para construir el tablero en **Power BI Desktop** en unos 10 minutos.

```text
powerbi/
├── modelo_estrella/              # dimensiones, 13 marts y muestra de 100.000 transacciones
├── medidas.dax                   # +25 medidas DAX comentadas
├── tema_fraude.json              # tema de colores (Vista → Temas → Examinar temas)
└── README.md
```

![Vista previa del tablero](../images/dashboard_preview.png)

> La imagen es una **vista previa de referencia** generada con matplotlib a partir de los marts; no es una captura de Power BI.

## Opción A — Modelo estrella desde CSV (recomendada)

1. *Obtener datos* → *Texto/CSV* y cargar desde `modelo_estrella/`: `dim_users`, `dim_cards`, `dim_mcc`,
   `dim_channel`, `dim_date` y `fact_transacciones_muestra`.
2. En *Modelo*, crear las relaciones (uno a muchos, desde la dimensión al hecho):
   - `dim_users[id]` → `fact_transacciones_muestra[client_id]`
   - `dim_cards[id]` → `fact_transacciones_muestra[card_id]`
   - `dim_mcc[mcc]` → `fact_transacciones_muestra[mcc]`
   - `dim_channel[use_chip]` → `fact_transacciones_muestra[use_chip]`
   - `dim_date[full_date]` → `fact_transacciones_muestra[txn_date]` (marcar `dim_date` como tabla de fechas)
3. Crear una tabla `_Medidas` (*Modelado → Nueva tabla*) y pegar las medidas de `medidas.dax`. Si usas la muestra
   CSV, reemplazar `fact_transactions` por `fact_transacciones_muestra` en las medidas.
4. Importar `tema_fraude.json` (*Vista → Temas → Examinar temas*).
5. Armar las dos páginas sugeridas abajo.

### Página 1 — Resumen ejecutivo

- Tarjetas: `[Total Transacciones]`, `[Transacciones Etiquetadas]`, `[Fraudes]`, `[Tasa de Fraude]`.
- Columnas y línea: `dim_date[year]` por `[Fraudes]` y `[Tasa de Fraude]`.
- Anillo: `dim_channel[channel_label]` por `[Fraudes]`.
- Barras: top 10 `dim_mcc[mcc_description]` por `[Fraudes]` (o usar `mart_fraude_mcc.csv`).
- Segmentadores: `dim_date[year]` y `dim_channel[channel_label]`.
- Nota: *“Tasas calculadas sobre transacciones etiquetadas (67% del total).”*

### Página 2 — Patrones y riesgo

- Matriz con formato condicional día × hora: `mart_fraude_hora_dia.csv`.
- Barras por `merchant_state`, rango de monto y tipo de tarjeta.
- Tarjetas: `[Tasa Fraude Online]`, `[Tasa Fraude Presencial]`, `[Tasa Fraude Internacional]`, `[Ticket Promedio Fraude]`.
- Top 10 clientes por `[Fraudes]` con `mart_fraude_cliente.csv`.

## Opción B — Conexión directa a SQL Server (datos completos)

1. *Obtener datos* → *SQL Server* → servidor `.\SQLEXPRESS`, base `FraudAnalytics`, modo *Importar*.
2. Cargar `dbo.fact_transactions`, `dbo.dim_users`, `dbo.dim_cards`, `dbo.dim_mcc`, `dbo.dim_channel`, `dbo.dim_date`.
3. Crear las mismas relaciones del punto 2 (las columnas se llaman igual que en los CSV).
4. Pegar `medidas.dax` tal cual (está escrito para `fact_transactions`).

## Notas

- Las medidas de tasas dividen entre transacciones **etiquetadas**, no sobre el total.
- `SAMEPERIODLASTYEAR` requiere que `dim_date` esté marcada como tabla de fechas y relacionada con el hecho.
- `[Monto Fraudulento]` puede ser negativo en segmentos con devoluciones; es el comportamiento esperado del dato.
- `[Fraudes Internacionales]` usa `LEN(merchant_state) > 2` porque los estados de EE. UU. tienen 2 letras y los países, más.
- `fact_transacciones_muestra.csv` tiene 100.000 transacciones etiquetadas; suficiente para un tablero de portafolio.
  Para las cifras completas usa SQL Server o los marts agregados.
