# Dashboard en Power BI — Fraude en transacciones con tarjeta

Esta carpeta tiene todo lo necesario para armar el tablero en **Power BI Desktop** en unos 15–20 minutos:

```text
dashboard/
├── guia_dashboard_powerbi.md   # este documento
├── medidas_dax.txt             # 25 medidas DAX comentadas
├── tema_fraude.json            # tema de colores (Vista → Temas → Buscar temas)
└── dashboard_fraude.pbix       # lo guardas tú al terminar la guía
```

> **Nota:** el archivo `.pbix` no viene incluido porque Power BI Desktop no estaba instalado en el equipo donde se armó el proyecto.
> La imagen de la sección 6 es una **vista previa de referencia** hecha con matplotlib a partir de los mismos datos;
> al terminar tu tablero, expórtalo como imagen y reemplaza `images/13_dashboard_powerbi.png` en el repositorio.

![Vista previa del dashboard](../images/13_dashboard_powerbi.png)

---

## 1. Cargar los datos

### Opción A — Desde SQL Server (recomendada)

Ya tienes las tablas en la base `FraudAnalytics` (ver `sql/01_crear_tablas.sql`):

1. *Obtener datos* → *SQL Server*.
2. Servidor: `.\SQLEXPRESS`. Base de datos: `FraudAnalytics`. Clic en *Aceptar*.
3. En el navegador marca las 6 tablas: `transactions`, `users`, `cards`, `mcc_codes`, `channels`, `dates` y elige **Cargar** (modo *Importar*).
   Importar 13,3 millones de filas toma unos minutos y ~1 GB de memoria.

### Opción B — Desde los CSV limpios (sin SQL Server)

*Obtener datos* → *Texto/CSV* y carga los archivos de `data/clean/`. En el asistente, **renombra** cada consulta así:
`transactions_clean.csv` → `transactions`, `users_clean.csv` → `users`, `cards_clean.csv` → `cards`,
`mcc_codes.csv` → `mcc_codes`, `channels.csv` → `channels`, `dates.csv` → `dates`.

En `transactions`, comprueba en Power Query que `zip` sea de tipo **Texto** (si no, se pierden los ceros a la izquierda como `02134`),
`amount` sea *Número decimal fijo*, `transaction_date` sea *Fecha y hora* e `is_fraud` sea *Número entero*.

---

## 2. Preparar el modelo

### Columnas nuevas en `transactions`

En Power Query (Editor → Agregar columna), con la tabla `transactions` seleccionada:

| Columna nueva | Cómo crearla | Para qué |
|---|---|---|
| `fecha` | Columna de fecha → **Solo fecha** → a partir de `transaction_date` | Relacionarla con `dates[full_date]` |
| `hora` | Columna de fecha → **Hora** → a partir de `transaction_date` | Análisis por hora del día |

En el editor de Power Query, `fecha` debe quedar como tipo *Fecha* y `hora` como *Número entero*.

Opcional (columnas calculadas con DAX en la vista *Datos*; el código está al final de `medidas_dax.txt`):

- `Rango Monto` en `transactions`: agrupa el monto en devolución, $0–9,99, $10–49,99, …, $1.000 o más.
- `Tipo Ubicación` en `transactions`: *En línea (sin país)*, *Estados Unidos* o *Internacional*.
- `Cuartil Ingreso` en `users`: Q1 (menor ingreso) a Q4 (mayor ingreso), con los percentiles 25, 50 y 75 de `yearly_income`.

```dax
Cuartil Ingreso =
VAR ingresos = ALL('users'[yearly_income])
VAR p25 = PERCENTILE.INC(ingresos, 0.25)
VAR p50 = PERCENTILE.INC(ingresos, 0.50)
VAR p75 = PERCENTILE.INC(ingresos, 0.75)
RETURN
    IF('users'[yearly_income] <= p25, "Q1 (menor ingreso)",
    IF('users'[yearly_income] <= p50, "Q2",
    IF('users'[yearly_income] <= p75, "Q3", "Q4 (mayor ingreso)")))
```

### Relaciones (vista *Modelo*)

Todas son **uno a muchos**, con el filtro en una sola dirección (de la dimensión hacia `transactions`):

| Desde (dimensión) | Hacia (hechos) |
|---|---|
| `dates[full_date]` | `transactions[fecha]` |
| `users[client_id]` | `transactions[client_id]` |
| `cards[card_id]` | `transactions[card_id]` |
| `mcc_codes[mcc]` | `transactions[mcc]` |
| `channels[use_chip]` | `transactions[use_chip]` |

- Selecciona `dates` y usa *Herramientas de tabla* → **Marcar como tabla de fechas** → columna `full_date`.
- **Oculta** las llaves foráneas de `transactions` (`client_id`, `card_id`, `mcc`, `use_chip`, `fecha`) para que no estorben en los visuales.
- En `users` y `cards` puedes ocultar `client_id` y `card_id` (siguen funcionando para las relaciones).

### Tabla de medidas

*Inicio* → *Especificar datos* → tabla vacía llamada `_Medidas`. Allí van las medidas del paso 3.

---

## 3. Medidas y tema

1. Abre `dashboard/medidas_dax.txt` y pega cada medida en `_Medidas` (*Vista de modelo* o *Vista de datos* → *Nueva medida*).
   Asigna el formato indicado en cada comentario (entero, moneda o porcentaje).
2. Aplica el tema: *Vista* → *Temas* → *Buscar temas* → `dashboard/tema_fraude.json`.
3. Fondo de las páginas: `#F3F6FB`; encabezado en `#0B1F3A` con texto blanco. El rojo `#DC2626` se reserva para fraude.

> Las tasas siempre se calculan sobre las **transacciones etiquetadas** (67,0% del total). Por eso la medida base es
> `Transacciones Etiquetadas = COUNT('transactions'[is_fraud])`: las transacciones sin etiqueta tienen `is_fraud` vacío.

---

## 4. Página 1 — «Resumen»

Tamaño 16:9. Un vistazo al problema en 6 tarjetas, una tendencia y tres cortes.

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│ Encabezado: Análisis de fraude en transacciones con tarjeta                 │
│ [Año ▾] [Canal ▾] [Ubicación ▾]                                              │
├──────────┬──────────┬──────────┬──────────┬──────────┬───────────────────────┤
│ Transac. │ Monto    │ Fraudes  │ Tasa de  │ Monto    │ Ticket prom. fraude   │
│ 13,3M    │ $571,8M  │ 13.332   │ fraude   │ defraud. │ $110 vs $43           │
├──────────┴──────────┴──────────┴──────────┴──────────┼───────────────────────┤
│ Fraude mensual: fraudes (columnas) y tasa (línea)    │ Tasa de fraude por    │
│                                                      │ canal                 │
│                                                      ├───────────────────────┤
│                                                      │ Tasa de fraude por    │
│                                                      │ tipo de ubicación     │
├──────────────────────────────────────────────────────┴───────────────────────┤
│ Tabla: categorías (MCC) con más riesgo · Top 10 por tasa (≥ 10.000 etiquet.) │
└──────────────────────────────────────────────────────────────────────────────┘
```

| Visual | Tipo | Campos y medidas |
|---|---|---|
| Segmentaciones | Segmentación de datos | `dates[year]`, `channels[channel_label]`, `transactions[Tipo Ubicación]` |
| Tarjetas KPI (6) | Tarjeta | `Total Transacciones`, `Monto Total`, `Fraudes`, `Tasa de Fraude %`, `Monto Defraudado`, `Ticket Promedio Fraude` |
| Fraude en el tiempo | Columnas y líneas | Eje X: `dates[full_date]` (jerarquía año/mes). Columnas: `Fraudes`. Línea: `Tasa de Fraude %` |
| Canal | Columnas agrupadas | Eje X: `channels[channel_label]`. Y: `Tasa de Fraude %`. Información sobre herramientas: `Fraudes`, `% del Total de Fraudes` |
| Ubicación | Columnas agrupadas | Eje X: `transactions[Tipo Ubicación]`. Y: `Tasa de Fraude %`. Herramientas: `Fraudes`, `Monto Defraudado` |
| Categorías de riesgo | Tabla | `mcc_codes[descripcion]`, `Transacciones Etiquetadas`, `Fraudes`, `Tasa de Fraude %`, `Monto Defraudado`. Ordenar por `Tasa de Fraude %` descendente. Filtro del visual: `Transacciones Etiquetadas` es mayor o igual que 10.000. Top N = 10 por `Tasa de Fraude %` |

**Pie de página sugerido:** «Las tasas se calculan sobre transacciones etiquetadas (67,0% del total). 2019 termina el 31 de octubre.»

---

## 5. Página 2 — «Patrones de fraude»

| Visual | Tipo | Campos y medidas |
|---|---|---|
| Categorías con mayor tasa | Barras horizontales | Eje Y: `mcc_codes[descripcion]`. X: `Tasa de Fraude %`. Filtro: `Transacciones Etiquetadas` ≥ 10.000; Top N = 12 por `Tasa de Fraude %`. Color condicional rojo si supera el promedio |
| Fraude por rango de monto | Columnas y líneas | Eje X: `transactions[Rango Monto]`. Columnas: `Fraudes`. Línea: `Tasa de Fraude %` |
| Mapa de calor día × hora | Matriz | Filas: `dates[day_name]`. Columnas: `transactions[hora]` (0–23). Valor: `Tasa de Fraude %`. Formato condicional → Color de fondo → escala de rojos |
| Tasa de fraude por hora | Gráfico de líneas | Eje X: `transactions[hora]`. Y: `Tasa de Fraude %` |
| Errores de validación | Barras horizontales | Eje Y: `transactions[error]` (excluir vacíos con el filtro del visual). X: `Tasa de Fraude %`. Filtro: `Transacciones Etiquetadas` ≥ 100. Top N = 8 por `Tasa de Fraude %`. Herramientas: `Fraudes`, `Total Transacciones` |
| Tarjetas de apoyo | Tarjeta / KPI | `% Monto Defraudado`, `Transacciones con Error`, `Variación de Fraudes vs Mes Anterior` (esta última como KPI de tendencia) |

---

## 6. Página 3 — «Clientes, tarjetas y comercios»

| Visual | Tipo | Campos y medidas |
|---|---|---|
| Grupo de edad | Columnas agrupadas | Eje X: `users[age_group]`. Y: `Tasa de Fraude %`. Herramientas: `Fraudes` |
| Cuartil de ingreso | Columnas agrupadas | Eje X: `users[Cuartil Ingreso]`. Y: `Tasa de Fraude %`. Herramientas: `Fraudes` |
| Tipo y marca de tarjeta | Columnas agrupadas | Eje X: `cards[card_type]` o `cards[card_brand]`. Y: `Tasa de Fraude %`. Herramientas: `Fraudes`, `Transacciones Etiquetadas` |
| Top clientes | Tabla | `users[client_id]`, `users[gender]`, `users[age_group]`, `Transacciones Etiquetadas`, `Fraudes`, `Tasa de Fraude %`, `Monto Defraudado`. Top N = 10 por `Fraudes` |
| Top comercios | Barras horizontales | Eje Y: `transactions[merchant_id]` (o `merchant_city`). X: `Fraudes`. Top N = 10 por `Fraudes`. Herramientas: `Tasa de Fraude %`, `Transacciones Etiquetadas` |
| Tarjetas de apoyo | Tarjeta | `Clientes con Fraude`, `% Clientes con Fraude`, `Comercios con Fraude` |

---

## 7. Guardar y publicar

1. *Archivo* → *Guardar como* → `dashboard/dashboard_fraude.pbix`.
2. *Archivo* → *Exportar* → *Exportar como imagen* (o una captura de pantalla) → guárdala como `images/13_dashboard_powerbi.png`
   para reemplazar la vista previa de este README.
3. Si publicas en Power BI Service, recuerda configurar la actualización de datos si conectaste por SQL Server.

**Rendimiento:** con 13,3 millones de filas, el modo *Importar* usa ~1 GB de RAM y los visuales responden bien.
Evita las columnas calculadas sobre `transactions` que no uses en los visuales (cada una se calcula para 13,3 millones de filas)
y prefiere las medidas DAX de `medidas_dax.txt`.
