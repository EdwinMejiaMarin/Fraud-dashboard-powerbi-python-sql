/* ============================================================================
   02_consultas.sql
   Proyecto: Análisis de fraude en transacciones con tarjeta
   Base: FraudAnalytics (SQL Server)

   Consultas de negocio sobre las tablas cargadas con 01_crear_tablas.sql.
   Convenciones:
     - etiquetadas = transacciones con is_fraud 0 o 1 (COUNT ignora los NULL)
     - fraudes     = SUM(is_fraud)
     - tasa_fraude = fraudes / etiquetadas * 100

   Ejecutar desde la raíz del proyecto y guardar la salida:
       sqlcmd -S .\SQLEXPRESS -E -C -d FraudAnalytics -f 65001 -W -s "|" ^
              -i sql\02_consultas.sql -o sql\resultados_consultas.txt
   ============================================================================ */

USE FraudAnalytics;
GO
SET NOCOUNT ON;
GO

/* ============================================================================
   1. INDICADORES GENERALES
   ============================================================================ */

PRINT '=== 1.1 RESUMEN GENERAL ===';
SELECT
    COUNT(*)                                    AS transacciones,
    CAST(SUM(amount) AS DECIMAL(16,2))          AS monto_total,
    CAST(AVG(amount) AS DECIMAL(10,2))          AS ticket_promedio,
    COUNT(DISTINCT client_id)                   AS clientes_activos,
    COUNT(DISTINCT card_id)                     AS tarjetas_activas,
    COUNT(DISTINCT merchant_id)                 AS comercios,
    COUNT(is_fraud)                             AS etiquetadas,
    CAST(100.0 * COUNT(is_fraud) / COUNT(*) AS DECIMAL(5,1)) AS cobertura_etiquetas_pct,
    CAST(SUM(is_fraud) AS INT)                  AS fraudes,
    CAST(100.0 * SUM(is_fraud) / NULLIF(COUNT(is_fraud), 0) AS DECIMAL(6,3)) AS tasa_fraude_pct,
    CAST(SUM(CASE WHEN is_fraud = 1 THEN amount END) AS DECIMAL(14,2)) AS monto_defraudado,
    CAST(100.0 * SUM(CASE WHEN is_fraud = 1 THEN amount END)
         / NULLIF(SUM(CASE WHEN is_fraud IS NOT NULL THEN amount END), 0) AS DECIMAL(6,3)) AS pct_monto_defraudado,
    CAST(AVG(CASE WHEN is_fraud = 1 THEN amount END) AS DECIMAL(10,2)) AS ticket_fraude,
    CAST(AVG(CASE WHEN is_fraud = 0 THEN amount END) AS DECIMAL(10,2)) AS ticket_no_fraude
FROM dbo.transactions;
GO

/* ============================================================================
   2. FRAUDE EN EL TIEMPO
   ============================================================================ */

PRINT '=== 2.1 FRAUDE POR AÑO ===';
SELECT
    YEAR(transaction_date)                      AS anio,
    COUNT(*)                                    AS transacciones,
    CAST(SUM(amount) AS DECIMAL(16,2))          AS monto,
    COUNT(is_fraud)                             AS etiquetadas,
    CAST(SUM(is_fraud) AS INT)                  AS fraudes,
    CAST(100.0 * SUM(is_fraud) / NULLIF(COUNT(is_fraud), 0) AS DECIMAL(6,3)) AS tasa_fraude_pct,
    CAST(SUM(CASE WHEN is_fraud = 1 THEN amount END) AS DECIMAL(14,2)) AS monto_defraudado
FROM dbo.transactions
GROUP BY YEAR(transaction_date)
ORDER BY anio;
GO

PRINT '=== 2.2 EVOLUCIÓN MENSUAL (variación con LAG y media móvil de 3 meses) ===';
WITH mensual AS (
    SELECT
        DATEFROMPARTS(YEAR(transaction_date), MONTH(transaction_date), 1) AS mes,
        COUNT(*)                           AS transacciones,
        COUNT(is_fraud)                    AS etiquetadas,
        SUM(is_fraud)                      AS fraudes,
        SUM(CASE WHEN is_fraud = 1 THEN amount END) AS monto_defraudado
    FROM dbo.transactions
    GROUP BY YEAR(transaction_date), MONTH(transaction_date)
)
SELECT
    mes,
    transacciones,
    etiquetadas,
    fraudes,
    CAST(100.0 * fraudes / NULLIF(etiquetadas, 0) AS DECIMAL(6,3)) AS tasa_fraude_pct,
    CAST(monto_defraudado AS DECIMAL(14,2)) AS monto_defraudado,
    LAG(fraudes) OVER (ORDER BY mes)        AS fraudes_mes_anterior,
    CAST(100.0 * (fraudes - LAG(fraudes) OVER (ORDER BY mes))
         / NULLIF(LAG(fraudes) OVER (ORDER BY mes), 0) AS DECIMAL(9,1)) AS variacion_pct,
    CAST(AVG(fraudes * 1.0) OVER (ORDER BY mes ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS DECIMAL(8,1)) AS media_movil_3m
FROM mensual
ORDER BY mes;
GO

PRINT '=== 2.3 TOP 10 MESES POR TASA DE FRAUDE ===';
WITH mensual AS (
    SELECT
        DATEFROMPARTS(YEAR(transaction_date), MONTH(transaction_date), 1) AS mes,
        COUNT(is_fraud) AS etiquetadas,
        SUM(is_fraud)   AS fraudes
    FROM dbo.transactions
    GROUP BY YEAR(transaction_date), MONTH(transaction_date)
),
tasas AS (
    SELECT mes, etiquetadas, fraudes,
           CAST(100.0 * fraudes / NULLIF(etiquetadas, 0) AS DECIMAL(6,3)) AS tasa_fraude_pct
    FROM mensual
)
SELECT TOP 10
    RANK() OVER (ORDER BY tasa_fraude_pct DESC) AS puesto,
    mes,
    etiquetadas,
    fraudes,
    tasa_fraude_pct
FROM tasas
ORDER BY tasa_fraude_pct DESC, mes;
GO

PRINT '=== 2.4 FRAUDE POR HORA DEL DÍA ===';
SELECT
    DATEPART(HOUR, transaction_date)            AS hora,
    COUNT(*)                                    AS transacciones,
    COUNT(is_fraud)                             AS etiquetadas,
    CAST(SUM(is_fraud) AS INT)                  AS fraudes,
    CAST(100.0 * SUM(is_fraud) / NULLIF(COUNT(is_fraud), 0) AS DECIMAL(6,3)) AS tasa_fraude_pct
FROM dbo.transactions
GROUP BY DATEPART(HOUR, transaction_date)
ORDER BY hora;
GO

PRINT '=== 2.5 FRAUDE POR DÍA DE LA SEMANA (1 = lunes ... 7 = domingo) ===';
WITH base AS (
    SELECT
        ((DATEPART(WEEKDAY, transaction_date) + @@DATEFIRST - 2) % 7) + 1 AS dia_semana,
        is_fraud
    FROM dbo.transactions
)
SELECT
    dia_semana,
    CASE dia_semana
        WHEN 1 THEN 'Lunes'     WHEN 2 THEN 'Martes'   WHEN 3 THEN 'Miércoles'
        WHEN 4 THEN 'Jueves'    WHEN 5 THEN 'Viernes'  WHEN 6 THEN 'Sábado'
        ELSE 'Domingo'
    END                                         AS dia,
    COUNT(*)                                    AS transacciones,
    COUNT(is_fraud)                             AS etiquetadas,
    CAST(SUM(is_fraud) AS INT)                  AS fraudes,
    CAST(100.0 * SUM(is_fraud) / NULLIF(COUNT(is_fraud), 0) AS DECIMAL(6,3)) AS tasa_fraude_pct
FROM base
GROUP BY dia_semana
ORDER BY dia_semana;
GO

/* ============================================================================
   3. CANAL Y UBICACIÓN
   ============================================================================ */

PRINT '=== 3.1 FRAUDE POR CANAL ===';
SELECT
    c.channel_label                             AS canal,
    COUNT(*)                                    AS transacciones,
    COUNT(t.is_fraud)                           AS etiquetadas,
    CAST(SUM(t.is_fraud) AS INT)                AS fraudes,
    CAST(100.0 * SUM(t.is_fraud) / SUM(SUM(t.is_fraud)) OVER () AS DECIMAL(5,1)) AS pct_fraudes,
    CAST(100.0 * SUM(t.is_fraud) / NULLIF(COUNT(t.is_fraud), 0) AS DECIMAL(6,3)) AS tasa_fraude_pct,
    CAST(SUM(CASE WHEN t.is_fraud = 1 THEN t.amount END) AS DECIMAL(14,2)) AS monto_defraudado,
    CAST(AVG(t.amount) AS DECIMAL(10,2))        AS ticket_promedio
FROM dbo.transactions t
JOIN dbo.channels c ON c.use_chip = t.use_chip
GROUP BY c.channel_label
ORDER BY fraudes DESC;
GO

PRINT '=== 3.2 FRAUDE POR TIPO DE UBICACIÓN ===';
WITH base AS (
    SELECT
        CASE
            WHEN merchant_country IS NULL            THEN 'En línea (sin país)'
            WHEN merchant_country = 'United States'  THEN 'Estados Unidos'
            ELSE 'Internacional'
        END AS tipo_ubicacion,
        amount, is_fraud
    FROM dbo.transactions
)
SELECT
    tipo_ubicacion,
    COUNT(*)                                    AS transacciones,
    COUNT(is_fraud)                             AS etiquetadas,
    CAST(SUM(is_fraud) AS INT)                  AS fraudes,
    CAST(100.0 * SUM(is_fraud) / NULLIF(COUNT(is_fraud), 0) AS DECIMAL(6,3)) AS tasa_fraude_pct,
    CAST(SUM(CASE WHEN is_fraud = 1 THEN amount END) AS DECIMAL(14,2)) AS monto_defraudado
FROM base
GROUP BY tipo_ubicacion
ORDER BY tasa_fraude_pct DESC;
GO

PRINT '=== 3.3 PAÍSES (fuera de EE. UU.): TOP 10 POR TRANSACCIONES ===';
SELECT TOP 10
    merchant_country                            AS pais,
    COUNT(*)                                    AS transacciones,
    COUNT(is_fraud)                             AS etiquetadas,
    CAST(SUM(is_fraud) AS INT)                  AS fraudes,
    CAST(100.0 * SUM(is_fraud) / NULLIF(COUNT(is_fraud), 0) AS DECIMAL(6,2)) AS tasa_fraude_pct
FROM dbo.transactions
WHERE merchant_country IS NOT NULL
  AND merchant_country <> 'United States'
GROUP BY merchant_country
ORDER BY transacciones DESC;
GO

PRINT '=== 3.4 ESTADOS DE EE. UU.: TOP 10 POR FRAUDES ===';
SELECT TOP 10
    merchant_state                              AS estado,
    COUNT(*)                                    AS transacciones,
    COUNT(is_fraud)                             AS etiquetadas,
    CAST(SUM(is_fraud) AS INT)                  AS fraudes,
    CAST(100.0 * SUM(is_fraud) / NULLIF(COUNT(is_fraud), 0) AS DECIMAL(6,3)) AS tasa_fraude_pct
FROM dbo.transactions
WHERE merchant_state IS NOT NULL
GROUP BY merchant_state
ORDER BY fraudes DESC;
GO

PRINT '=== 3.5 CIUDADES: TOP 10 POR FRAUDES (sin transacciones online) ===';
SELECT TOP 10
    merchant_city                               AS ciudad,
    merchant_state                              AS estado,
    merchant_country                            AS pais,
    COUNT(*)                                    AS transacciones,
    CAST(SUM(is_fraud) AS INT)                  AS fraudes,
    CAST(100.0 * SUM(is_fraud) / NULLIF(COUNT(is_fraud), 0) AS DECIMAL(6,2)) AS tasa_fraude_pct
FROM dbo.transactions
WHERE merchant_city <> 'ONLINE'
GROUP BY merchant_city, merchant_state, merchant_country
ORDER BY fraudes DESC;
GO

/* ============================================================================
   4. CATEGORÍAS DE COMERCIO (MCC)
   ============================================================================ */

PRINT '=== 4.1 TOP 12 CATEGORÍAS POR TASA DE FRAUDE (mínimo 10.000 etiquetadas) ===';
SELECT TOP 12
    m.mcc,
    m.descripcion                               AS categoria,
    COUNT(*)                                    AS transacciones,
    COUNT(t.is_fraud)                           AS etiquetadas,
    CAST(SUM(t.is_fraud) AS INT)                AS fraudes,
    CAST(100.0 * SUM(t.is_fraud) / NULLIF(COUNT(t.is_fraud), 0) AS DECIMAL(6,3)) AS tasa_fraude_pct,
    CAST(SUM(CASE WHEN t.is_fraud = 1 THEN t.amount END) AS DECIMAL(14,2)) AS monto_defraudado
FROM dbo.transactions t
JOIN dbo.mcc_codes m ON m.mcc = t.mcc
GROUP BY m.mcc, m.descripcion
HAVING COUNT(t.is_fraud) >= 10000
ORDER BY tasa_fraude_pct DESC;
GO

PRINT '=== 4.2 TOP 10 CATEGORÍAS POR CANTIDAD DE FRAUDES (con % y acumulado) ===';
WITH por_mcc AS (
    SELECT
        m.mcc,
        m.descripcion                           AS categoria,
        COUNT(*)                                AS transacciones,
        COUNT(t.is_fraud)                       AS etiquetadas,
        SUM(t.is_fraud)                         AS fraudes
    FROM dbo.transactions t
    JOIN dbo.mcc_codes m ON m.mcc = t.mcc
    GROUP BY m.mcc, m.descripcion
),
ranking AS (
    SELECT
        por_mcc.*,
        CAST(100.0 * fraudes / NULLIF(etiquetadas, 0) AS DECIMAL(6,3)) AS tasa_fraude_pct,
        ROW_NUMBER() OVER (ORDER BY fraudes DESC, mcc)                AS posicion,
        SUM(fraudes) OVER ()                                          AS total_fraudes,
        SUM(fraudes) OVER (ORDER BY fraudes DESC, mcc ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS fraudes_acumulados
    FROM por_mcc
)
SELECT TOP 10
    posicion,
    mcc,
    categoria,
    transacciones,
    etiquetadas,
    fraudes,
    tasa_fraude_pct,
    CAST(100.0 * fraudes / total_fraudes AS DECIMAL(5,1))              AS pct_fraudes,
    CAST(100.0 * fraudes_acumulados / total_fraudes AS DECIMAL(5,1))   AS pct_acumulado
FROM ranking
ORDER BY posicion;
GO

/* ============================================================================
   5. MONTO Y ERRORES DE VALIDACIÓN
   ============================================================================ */

PRINT '=== 5.1 FRAUDE POR RANGO DE MONTO ===';
WITH base AS (
    SELECT
        CASE
            WHEN amount < 0    THEN '1. Devolución (< $0)'
            WHEN amount < 10   THEN '2. $0 a $9,99'
            WHEN amount < 50   THEN '3. $10 a $49,99'
            WHEN amount < 100  THEN '4. $50 a $99,99'
            WHEN amount < 500  THEN '5. $100 a $499,99'
            WHEN amount < 1000 THEN '6. $500 a $999,99'
            ELSE '7. $1.000 o más'
        END AS rango_monto,
        amount, is_fraud
    FROM dbo.transactions
)
SELECT
    rango_monto,
    COUNT(*)                                    AS transacciones,
    COUNT(is_fraud)                             AS etiquetadas,
    CAST(SUM(is_fraud) AS INT)                  AS fraudes,
    CAST(100.0 * SUM(is_fraud) / NULLIF(COUNT(is_fraud), 0) AS DECIMAL(6,3)) AS tasa_fraude_pct,
    CAST(SUM(CASE WHEN is_fraud = 1 THEN amount END) AS DECIMAL(14,2)) AS monto_defraudado
FROM base
GROUP BY rango_monto
ORDER BY rango_monto;
GO

PRINT '=== 5.2 FRAUDE SEGÚN ERROR DE VALIDACIÓN (mínimo 100 etiquetadas) ===';
SELECT
    COALESCE(error, 'Sin error')                AS error,
    COUNT(*)                                    AS transacciones,
    COUNT(is_fraud)                             AS etiquetadas,
    CAST(SUM(is_fraud) AS INT)                  AS fraudes,
    CAST(100.0 * SUM(is_fraud) / NULLIF(COUNT(is_fraud), 0) AS DECIMAL(6,3)) AS tasa_fraude_pct
FROM dbo.transactions
GROUP BY COALESCE(error, 'Sin error')
HAVING COUNT(is_fraud) >= 100
ORDER BY tasa_fraude_pct DESC;
GO

/* ============================================================================
   6. CLIENTE Y TARJETA
   ============================================================================ */

PRINT '=== 6.1 FRAUDE POR TIPO DE TARJETA ===';
SELECT
    c.card_type                                 AS tipo_tarjeta,
    COUNT(*)                                    AS transacciones,
    COUNT(t.is_fraud)                           AS etiquetadas,
    CAST(SUM(t.is_fraud) AS INT)                AS fraudes,
    CAST(100.0 * SUM(t.is_fraud) / NULLIF(COUNT(t.is_fraud), 0) AS DECIMAL(6,3)) AS tasa_fraude_pct
FROM dbo.transactions t
JOIN dbo.cards c ON c.card_id = t.card_id
GROUP BY c.card_type
ORDER BY tasa_fraude_pct DESC;
GO

PRINT '=== 6.2 FRAUDE POR MARCA DE TARJETA ===';
SELECT
    c.card_brand                                AS marca,
    COUNT(*)                                    AS transacciones,
    COUNT(t.is_fraud)                           AS etiquetadas,
    CAST(SUM(t.is_fraud) AS INT)                AS fraudes,
    CAST(100.0 * SUM(t.is_fraud) / NULLIF(COUNT(t.is_fraud), 0) AS DECIMAL(6,3)) AS tasa_fraude_pct
FROM dbo.transactions t
JOIN dbo.cards c ON c.card_id = t.card_id
GROUP BY c.card_brand
ORDER BY tasa_fraude_pct DESC;
GO

PRINT '=== 6.3 FRAUDE POR GRUPO DE EDAD DEL CLIENTE ===';
SELECT
    u.age_group                                 AS grupo_edad,
    COUNT(*)                                    AS transacciones,
    COUNT(t.is_fraud)                           AS etiquetadas,
    CAST(SUM(t.is_fraud) AS INT)                AS fraudes,
    CAST(100.0 * SUM(t.is_fraud) / NULLIF(COUNT(t.is_fraud), 0) AS DECIMAL(6,3)) AS tasa_fraude_pct
FROM dbo.transactions t
JOIN dbo.users u ON u.client_id = t.client_id
GROUP BY u.age_group
ORDER BY u.age_group;
GO

PRINT '=== 6.4 FRAUDE POR CUARTIL DE INGRESO ANUAL DEL CLIENTE ===';
WITH usuarios AS (
    SELECT client_id, NTILE(4) OVER (ORDER BY yearly_income, client_id) AS cuartil
    FROM dbo.users
)
SELECT
    u.cuartil                                   AS cuartil_ingreso,
    COUNT(*)                                    AS transacciones,
    COUNT(t.is_fraud)                           AS etiquetadas,
    CAST(SUM(t.is_fraud) AS INT)                AS fraudes,
    CAST(100.0 * SUM(t.is_fraud) / NULLIF(COUNT(t.is_fraud), 0) AS DECIMAL(6,3)) AS tasa_fraude_pct
FROM dbo.transactions t
JOIN usuarios u ON u.client_id = t.client_id
GROUP BY u.cuartil
ORDER BY u.cuartil;
GO

PRINT '=== 6.5 CLIENTES ACTIVOS Y CLIENTES CON AL MENOS UN FRAUDE ===';
SELECT
    COUNT(DISTINCT client_id)                                        AS clientes_activos,
    COUNT(DISTINCT CASE WHEN is_fraud = 1 THEN client_id END)        AS clientes_con_fraude,
    CAST(100.0 * COUNT(DISTINCT CASE WHEN is_fraud = 1 THEN client_id END)
         / NULLIF(COUNT(DISTINCT client_id), 0) AS DECIMAL(5,1))     AS pct_clientes_con_fraude
FROM dbo.transactions;
GO

PRINT '=== 6.6 TOP 10 CLIENTES POR CANTIDAD DE FRAUDES ===';
SELECT TOP 10
    t.client_id,
    u.age_group                                 AS grupo_edad,
    u.gender                                    AS genero,
    COUNT(*)                                    AS transacciones,
    COUNT(t.is_fraud)                           AS etiquetadas,
    CAST(SUM(t.is_fraud) AS INT)                AS fraudes,
    RANK() OVER (ORDER BY SUM(t.is_fraud) DESC) AS puesto,
    CAST(100.0 * SUM(t.is_fraud) / NULLIF(COUNT(t.is_fraud), 0) AS DECIMAL(6,2)) AS tasa_fraude_pct,
    CAST(SUM(CASE WHEN t.is_fraud = 1 THEN t.amount END) AS DECIMAL(14,2)) AS monto_defraudado
FROM dbo.transactions t
JOIN dbo.users u ON u.client_id = t.client_id
GROUP BY t.client_id, u.age_group, u.gender
ORDER BY fraudes DESC, t.client_id;
GO

PRINT '=== 6.7 TOP 10 COMERCIOS POR CANTIDAD DE FRAUDES ===';
SELECT TOP 10
    t.merchant_id,
    t.merchant_city                             AS ciudad,
    t.merchant_state                            AS estado,
    m.descripcion                               AS categoria,
    COUNT(*)                                    AS transacciones,
    COUNT(t.is_fraud)                           AS etiquetadas,
    CAST(SUM(t.is_fraud) AS INT)                AS fraudes,
    CAST(100.0 * SUM(t.is_fraud) / NULLIF(COUNT(t.is_fraud), 0) AS DECIMAL(6,2)) AS tasa_fraude_pct
FROM dbo.transactions t
JOIN dbo.mcc_codes m ON m.mcc = t.mcc
GROUP BY t.merchant_id, t.merchant_city, t.merchant_state, m.descripcion
ORDER BY fraudes DESC;
GO

/* ============================================================================
   7. REGLAS SIMPLES DE PRIORIZACIÓN
   ============================================================================ */

PRINT '=== 7.1 EVALUACIÓN DE REGLAS SOBRE TRANSACCIONES ETIQUETADAS ===';
WITH base AS (
    SELECT
        amount,
        is_fraud,
        CASE WHEN use_chip = 'Online Transaction' THEN 1 ELSE 0 END AS online,
        CASE WHEN merchant_country IS NOT NULL AND merchant_country <> 'United States' THEN 1 ELSE 0 END AS internacional,
        CASE WHEN error LIKE '%Bad CVV%'
               OR error LIKE '%Bad Card Number%'
               OR error LIKE '%Bad Expiration%' THEN 1 ELSE 0 END AS error_validacion
    FROM dbo.transactions
    WHERE is_fraud IS NOT NULL
),
reglas AS (
    SELECT 'Online' AS regla, online AS marca, is_fraud FROM base
    UNION ALL
    SELECT 'Online y monto >= $100', CASE WHEN online = 1 AND amount >= 100 THEN 1 ELSE 0 END, is_fraud FROM base
    UNION ALL
    SELECT 'Comercio internacional', internacional, is_fraud FROM base
    UNION ALL
    SELECT 'Error de validación (CVV, tarjeta o vencimiento)', error_validacion, is_fraud FROM base
    UNION ALL
    SELECT 'Online o internacional', CASE WHEN online = 1 OR internacional = 1 THEN 1 ELSE 0 END, is_fraud FROM base
    UNION ALL
    SELECT 'Online, internacional o error de validación',
           CASE WHEN online = 1 OR internacional = 1 OR error_validacion = 1 THEN 1 ELSE 0 END, is_fraud FROM base
)
SELECT
    regla,
    SUM(marca)                                  AS marcadas,
    CAST(100.0 * SUM(marca) / (SELECT COUNT(*) FROM base) AS DECIMAL(5,2)) AS pct_etiquetadas,
    SUM(CASE WHEN marca = 1 AND is_fraud = 1 THEN 1 ELSE 0 END) AS fraudes_detectados,
    CAST(100.0 * SUM(CASE WHEN marca = 1 AND is_fraud = 1 THEN 1 ELSE 0 END)
         / (SELECT SUM(is_fraud) FROM base) AS DECIMAL(5,1)) AS recall_pct,
    CAST(100.0 * SUM(CASE WHEN marca = 1 AND is_fraud = 1 THEN 1 ELSE 0 END)
         / NULLIF(SUM(marca), 0) AS DECIMAL(6,2)) AS precision_pct
FROM reglas
GROUP BY regla
ORDER BY recall_pct DESC;
GO
