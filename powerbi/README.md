# Power BI — Recursos del tablero

Esta carpeta deja **todo listo** para construir el tablero de fraude en Power BI Desktop sin partir de cero.

```text
powerbi/
├── dax/medidas.dax          # +25 medidas DAX comentadas (volumen, tasas, montos, canal, tiempo, ranking)
├── modelo_estrella/         # CSV del modelo estrella + muestra de hechos + 13 marts agregados
├── tema/tema_fraude.json    # Tema de colores del proyecto (Importar en Vista → Temas)
└── README.md
```

## Inicio rápido

1. Carga en Power BI Desktop los archivos de `modelo_estrella/` (o conéctate a SQL Server `.\SQLEXPRESS`, BD `FraudAnalytics`).
2. Crea las relaciones 1:N descritas en `docs/guia_power_bi.md`.
3. Pega las medidas de `dax/medidas.dax` en una tabla `_Medidas`.
4. Importa el tema `tema/tema_fraude.json`.
5. Arma las dos páginas sugeridas en la guía (Resumen ejecutivo y Patrones de riesgo).

Guía detallada paso a paso: [`docs/guia_power_bi.md`](../docs/guia_power_bi.md).
Vista previa estilizada: `reports/figures/dashboard_preview.png`.

> **Nota:** la muestra `fact_transacciones_muestra.csv` tiene 100.000 transacciones etiquetadas (suficiente para un
> tablero de portafolio). Para las cifras completas de 13,3M usa la conexión a SQL Server o los marts agregados.
