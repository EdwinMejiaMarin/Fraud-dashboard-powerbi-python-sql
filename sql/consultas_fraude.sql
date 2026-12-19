/* =========================================================================
   Consultas de negocio sobre la base FraudAnalytics (SQL Server).
   Requiere las tablas dbo.fact_transactions, dbo.dim_channel, dbo.dim_mcc,
   dbo.dim_cards y dbo.dim_users (ver README).
   Ejecutar: sqlcmd -S .\SQLEXPRESS -E -C -d FraudAnalytics -i sql\consultas_fraude.sql
   ========================================================================= */

USE FraudAnalytics;
GO
SET NOCOUNT ON;
GO

PRINT '=== 1. RESUMEN GENERAL ===';
SELECT
    COUNT(*) AS total_transacciones,
    SUM(CAST(is_labeled AS INT)) AS transacciones_etiquetadas,
    CAST(ROUND(AVG(CAST(is_labeled AS FLOAT)) * 100, 2) AS DECIMAL(5,2)) AS cobertura_etiquetas_pct,
    SUM(CAST(is_fraud AS INT)) AS fraudes,
    CAST(ROUND(SUM(CAST(is_fraud AS INT)) * 100.0 / NULLIF(SUM(CAST(is_labeled AS INT)), 0), 4) AS DECIMAL(8,4)) AS tasa_fraude_pct,
    CAST(SUM(amount) AS DECIMAL(16,2)) AS monto_total,
    CAST(SUM(CASE WHEN is_fraud = 1 THEN amount END) AS DECIMAL(16,2)) AS monto_fraudulento,
    CAST(AVG(CASE WHEN is_fraud = 1 THEN amount END) AS DECIMAL(10,2)) AS ticket_promedio_fraude,
    CAST(AVG(CASE WHEN is_fraud = 0 THEN amount END) AS DECIMAL(10,2)) AS ticket_promedio_no_fraude
FROM dbo.fact_transactions;
GO

PRINT '=== 2. FRAUDE POR AÑO ===';
SELECT
    YEAR(txn_date) AS anio,
    COUNT(*) AS transacciones,
    COUNT(CASE WHEN is_labeled = 1 THEN 1 END) AS etiquetadas,
    SUM(CAST(is_fraud AS INT)) AS fraudes,
    CAST(ROUND(SUM(CAST(is_fraud AS INT)) * 100.0 / NULLIF(COUNT(CASE WHEN is_labeled = 1 THEN 1 END), 0), 4) AS DECIMAL(8,4)) AS tasa_fraude_pct,
    CAST(SUM(CASE WHEN is_fraud = 1 THEN amount END) AS DECIMAL(16,2)) AS monto_fraudulento
FROM dbo.fact_transactions
GROUP BY YEAR(txn_date)
ORDER BY anio;
GO

PRINT '=== 3. FRAUDE POR CANAL ===';
SELECT
    f.use_chip AS canal,
    c.channel_label AS canal_etiqueta,
    COUNT(CASE WHEN f.is_labeled = 1 THEN 1 END) AS etiquetadas,
    SUM(CAST(f.is_fraud AS INT)) AS fraudes,
    CAST(ROUND(SUM(CAST(f.is_fraud AS INT)) * 100.0 / NULLIF(COUNT(CASE WHEN f.is_labeled = 1 THEN 1 END), 0), 4) AS DECIMAL(8,4)) AS tasa_fraude_pct,
    CAST(SUM(CASE WHEN f.is_fraud = 1 THEN f.amount END) AS DECIMAL(16,2)) AS monto_fraudulento
FROM dbo.fact_transactions f
JOIN dbo.dim_channel c ON c.use_chip = f.use_chip
GROUP BY f.use_chip, c.channel_label
ORDER BY fraudes DESC;
GO

PRINT '=== 4. TOP 10 MCC POR TASA DE FRAUDE (mín. 5.000 etiquetadas) ===';
SELECT TOP 10
    f.mcc,
    m.mcc_description AS categoria,
    COUNT(CASE WHEN f.is_labeled = 1 THEN 1 END) AS etiquetadas,
    SUM(CAST(f.is_fraud AS INT)) AS fraudes,
    CAST(ROUND(SUM(CAST(f.is_fraud AS INT)) * 100.0 / NULLIF(COUNT(CASE WHEN f.is_labeled = 1 THEN 1 END), 0), 4) AS DECIMAL(8,4)) AS tasa_fraude_pct
FROM dbo.fact_transactions f
JOIN dbo.dim_mcc m ON m.mcc = f.mcc
GROUP BY f.mcc, m.mcc_description
HAVING COUNT(CASE WHEN f.is_labeled = 1 THEN 1 END) >= 5000
ORDER BY tasa_fraude_pct DESC;
GO

PRINT '=== 5. TOP 12 ESTADOS/PAÍSES POR FRAUDES ===';
SELECT TOP 12
    COALESCE(merchant_state, 'Sin estado / no presencial') AS estado,
    COUNT(CASE WHEN is_labeled = 1 THEN 1 END) AS etiquetadas,
    SUM(CAST(is_fraud AS INT)) AS fraudes,
    CAST(ROUND(SUM(CAST(is_fraud AS INT)) * 100.0 / NULLIF(COUNT(CASE WHEN is_labeled = 1 THEN 1 END), 0), 4) AS DECIMAL(8,4)) AS tasa_fraude_pct
FROM dbo.fact_transactions
GROUP BY merchant_state
ORDER BY fraudes DESC;
GO

PRINT '=== 6. FRAUDE POR HORA DEL DÍA ===';
SELECT
    DATEPART(HOUR, txn_date) AS hora,
    COUNT(CASE WHEN is_labeled = 1 THEN 1 END) AS etiquetadas,
    SUM(CAST(is_fraud AS INT)) AS fraudes,
    CAST(ROUND(SUM(CAST(is_fraud AS INT)) * 100.0 / NULLIF(COUNT(CASE WHEN is_labeled = 1 THEN 1 END), 0), 4) AS DECIMAL(8,4)) AS tasa_fraude_pct
FROM dbo.fact_transactions
GROUP BY DATEPART(HOUR, txn_date)
ORDER BY hora;
GO

PRINT '=== 7. FRAUDE POR MARCA Y TIPO DE TARJETA ===';
SELECT
    c.card_brand AS marca,
    c.card_type AS tipo_tarjeta,
    COUNT(CASE WHEN f.is_labeled = 1 THEN 1 END) AS etiquetadas,
    SUM(CAST(f.is_fraud AS INT)) AS fraudes,
    CAST(ROUND(SUM(CAST(f.is_fraud AS INT)) * 100.0 / NULLIF(COUNT(CASE WHEN f.is_labeled = 1 THEN 1 END), 0), 4) AS DECIMAL(8,4)) AS tasa_fraude_pct
FROM dbo.fact_transactions f
JOIN dbo.dim_cards c ON c.id = f.card_id
GROUP BY c.card_brand, c.card_type
ORDER BY fraudes DESC;
GO

PRINT '=== 8. TOP 10 CLIENTES CON MÁS FRAUDES ===';
SELECT TOP 10
    f.client_id,
    u.current_age AS edad,
    u.gender AS genero,
    u.credit_score AS puntaje_credito,
    COUNT(CASE WHEN f.is_labeled = 1 THEN 1 END) AS etiquetadas,
    SUM(CAST(f.is_fraud AS INT)) AS fraudes,
    CAST(SUM(CASE WHEN f.is_fraud = 1 THEN f.amount END) AS DECIMAL(16,2)) AS monto_fraudulento
FROM dbo.fact_transactions f
JOIN dbo.dim_users u ON u.id = f.client_id
GROUP BY f.client_id, u.current_age, u.gender, u.credit_score
ORDER BY fraudes DESC, monto_fraudulento DESC;
GO

PRINT '=== 9. CALIDAD E INTEGRIDAD DE DATOS ===';
SELECT
    (SELECT COUNT(*) FROM dbo.fact_transactions) AS filas_hechos,
    (SELECT COUNT(*) FROM dbo.fact_transactions WHERE is_labeled = 1) AS etiquetadas,
    (SELECT COUNT(*) FROM dbo.fact_transactions WHERE errors IS NOT NULL) AS con_error,
    (SELECT COUNT(*) FROM dbo.fact_transactions WHERE merchant_state IS NULL) AS sin_estado,
    (SELECT COUNT(*) FROM dbo.fact_transactions WHERE zip IS NULL) AS sin_zip,
    (SELECT COUNT(*) FROM dbo.fact_transactions WHERE amount < 0) AS montos_negativos,
    (SELECT COUNT(*) FROM dbo.dim_users) AS usuarios,
    (SELECT COUNT(*) FROM dbo.dim_cards) AS tarjetas,
    (SELECT COUNT(*) FROM dbo.dim_mcc) AS categorias_mcc;
GO
