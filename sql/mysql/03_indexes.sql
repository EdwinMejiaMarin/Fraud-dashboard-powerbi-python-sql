-- ============================================================================
-- Script: 03_indexes.sql (MySQL)
-- PK, índices y claves foráneas de fact_transactions. Ejecutar tras la carga.
-- ============================================================================

USE fraud_analytics;

ALTER TABLE fact_transactions
    ADD PRIMARY KEY (id),
    ADD INDEX idx_fact_txn_date (txn_date),
    ADD INDEX idx_fact_client (client_id),
    ADD INDEX idx_fact_card (card_id),
    ADD INDEX idx_fact_mcc (mcc),
    ADD INDEX idx_fact_channel (use_chip),
    ADD INDEX idx_fact_fraude (is_fraud, txn_date);

ALTER TABLE fact_transactions
    ADD CONSTRAINT fk_fact_client FOREIGN KEY (client_id) REFERENCES dim_users (id),
    ADD CONSTRAINT fk_fact_card FOREIGN KEY (card_id) REFERENCES dim_cards (id),
    ADD CONSTRAINT fk_fact_mcc FOREIGN KEY (mcc) REFERENCES dim_mcc (mcc),
    ADD CONSTRAINT fk_fact_channel FOREIGN KEY (use_chip) REFERENCES dim_channel (use_chip),
    ADD CONSTRAINT ck_fact_etiqueta_coherente CHECK (
        (is_labeled = 1 AND is_fraud IS NOT NULL) OR
        (is_labeled = 0 AND is_fraud IS NULL)
    );

ANALYZE TABLE fact_transactions;
