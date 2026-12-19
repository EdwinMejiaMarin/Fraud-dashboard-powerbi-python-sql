-- ============================================================================
-- Script: 04_consultas_analiticas.sql (MySQL)
-- Consultas de negocio equivalentes a las de SQL Server.
-- ============================================================================

USE fraud_analytics;

-- 1. Resumen general
SELECT
    COUNT(*) AS total_transacciones,
    SUM(is_labeled) AS transacciones_etiquetadas,
    ROUND(AVG(is_labeled) * 100, 2) AS cobertura_etiquetas_pct,
    SUM(is_fraud) AS fraudes,
    ROUND(SUM(is_fraud) * 100.0 / NULLIF(SUM(is_labeled), 0), 4) AS tasa_fraude_pct,
    ROUND(SUM(amount), 2) AS monto_total,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount END), 2) AS monto_fraudulento,
    ROUND(AVG(CASE WHEN is_fraud = 1 THEN amount END), 2) AS ticket_promedio_fraude,
    ROUND(AVG(CASE WHEN is_fraud = 0 THEN amount END), 2) AS ticket_promedio_no_fraude
FROM fact_transactions;

-- 2. Fraude por año
SELECT
    YEAR(txn_date) AS anio,
    COUNT(*) AS transacciones,
    SUM(is_labeled) AS etiquetadas,
    SUM(is_fraud) AS fraudes,
    ROUND(SUM(is_fraud) * 100.0 / NULLIF(SUM(is_labeled), 0), 4) AS tasa_fraude_pct,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount END), 2) AS monto_fraudulento
FROM fact_transactions
GROUP BY YEAR(txn_date)
ORDER BY anio;

-- 3. Fraude por canal
SELECT
    f.use_chip AS canal,
    c.channel_label AS canal_etiqueta,
    SUM(f.is_labeled) AS etiquetadas,
    SUM(f.is_fraud) AS fraudes,
    ROUND(SUM(f.is_fraud) * 100.0 / NULLIF(SUM(f.is_labeled), 0), 4) AS tasa_fraude_pct,
    ROUND(SUM(CASE WHEN f.is_fraud = 1 THEN f.amount END), 2) AS monto_fraudulento
FROM fact_transactions f
JOIN dim_channel c ON c.use_chip = f.use_chip
GROUP BY f.use_chip, c.channel_label
ORDER BY fraudes DESC;

-- 4. Top 10 MCC por tasa de fraude (mínimo 5.000 etiquetadas)
SELECT
    f.mcc,
    m.mcc_description AS categoria,
    SUM(f.is_labeled) AS etiquetadas,
    SUM(f.is_fraud) AS fraudes,
    ROUND(SUM(f.is_fraud) * 100.0 / NULLIF(SUM(f.is_labeled), 0), 4) AS tasa_fraude_pct
FROM fact_transactions f
JOIN dim_mcc m ON m.mcc = f.mcc
GROUP BY f.mcc, m.mcc_description
HAVING etiquetadas >= 5000
ORDER BY tasa_fraude_pct DESC
LIMIT 10;

-- 5. Top 12 estados/países por fraudes
SELECT
    COALESCE(merchant_state, 'Sin estado / no presencial') AS estado,
    SUM(is_labeled) AS etiquetadas,
    SUM(is_fraud) AS fraudes,
    ROUND(SUM(is_fraud) * 100.0 / NULLIF(SUM(is_labeled), 0), 4) AS tasa_fraude_pct
FROM fact_transactions
GROUP BY merchant_state
ORDER BY fraudes DESC
LIMIT 12;

-- 6. Fraude por hora
SELECT
    HOUR(txn_date) AS hora,
    SUM(is_labeled) AS etiquetadas,
    SUM(is_fraud) AS fraudes,
    ROUND(SUM(is_fraud) * 100.0 / NULLIF(SUM(is_labeled), 0), 4) AS tasa_fraude_pct
FROM fact_transactions
GROUP BY HOUR(txn_date)
ORDER BY hora;

-- 7. Fraude por marca y tipo de tarjeta
SELECT
    c.card_brand AS marca,
    c.card_type AS tipo_tarjeta,
    SUM(f.is_labeled) AS etiquetadas,
    SUM(f.is_fraud) AS fraudes,
    ROUND(SUM(f.is_fraud) * 100.0 / NULLIF(SUM(f.is_labeled), 0), 4) AS tasa_fraude_pct
FROM fact_transactions f
JOIN dim_cards c ON c.id = f.card_id
GROUP BY c.card_brand, c.card_type
ORDER BY fraudes DESC;

-- 8. Top 10 clientes con más fraudes
SELECT
    f.client_id,
    u.current_age AS edad,
    u.gender AS genero,
    u.credit_score AS puntaje_credito,
    SUM(f.is_labeled) AS etiquetadas,
    SUM(f.is_fraud) AS fraudes,
    ROUND(SUM(CASE WHEN f.is_fraud = 1 THEN f.amount END), 2) AS monto_fraudulento
FROM fact_transactions f
JOIN dim_users u ON u.id = f.client_id
GROUP BY f.client_id, u.current_age, u.gender, u.credit_score
ORDER BY fraudes DESC, monto_fraudulento DESC
LIMIT 10;
