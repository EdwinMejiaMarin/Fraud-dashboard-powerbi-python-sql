-- ============================================================================
-- Script: 02_load_data.sql (MySQL)
-- Carga los CSV generados por `python -m src.etl` con LOAD DATA LOCAL INFILE.
-- Requiere: local_infile = 1 en el servidor y el cliente (lo configura load_mysql.py).
-- Los marcadores {{DIM_DIR}} y {{FACT_DIR}} son reemplazados por src/load_mysql.py.
-- ============================================================================

USE fraud_analytics;

SET FOREIGN_KEY_CHECKS = 0;
TRUNCATE TABLE fact_transactions;
TRUNCATE TABLE dim_users;
TRUNCATE TABLE dim_cards;
TRUNCATE TABLE dim_mcc;
TRUNCATE TABLE dim_channel;
TRUNCATE TABLE dim_date;
SET FOREIGN_KEY_CHECKS = 1;

LOAD DATA LOCAL INFILE '{{DIM_DIR}}/dim_users.csv'
INTO TABLE dim_users
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(id, current_age, retirement_age, birth_year, birth_month, gender, address, latitude, longitude,
 per_capita_income, yearly_income, total_debt, credit_score, num_credit_cards, debt_to_income, age_group);

LOAD DATA LOCAL INFILE '{{DIM_DIR}}/dim_cards.csv'
INTO TABLE dim_cards
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(id, client_id, card_brand, card_type, card_last4, expires, has_chip, num_cards_issued,
 credit_limit, acct_open_date, acct_open_year, year_pin_last_changed, card_on_dark_web);

LOAD DATA LOCAL INFILE '{{DIM_DIR}}/dim_mcc.csv'
INTO TABLE dim_mcc
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(mcc, mcc_description);

LOAD DATA LOCAL INFILE '{{DIM_DIR}}/dim_channel.csv'
INTO TABLE dim_channel
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(use_chip, channel_group, channel_label);

LOAD DATA LOCAL INFILE '{{DIM_DIR}}/dim_date.csv'
INTO TABLE dim_date
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(full_date, year, quarter, month, month_name, day, day_of_week, day_name, is_weekend);

LOAD DATA LOCAL INFILE '{{FACT_DIR}}/fact_transactions.csv'
INTO TABLE fact_transactions
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' ESCAPED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(id, @txn_date, client_id, card_id, amount, use_chip, merchant_id, @merchant_city, @merchant_state,
 @zip, mcc, @errors, @is_fraud, is_labeled)
SET
  txn_date = @txn_date,
  merchant_city = NULLIF(@merchant_city, ''),
  merchant_state = NULLIF(@merchant_state, ''),
  zip = NULLIF(@zip, ''),
  errors = NULLIF(@errors, ''),
  is_fraud = NULLIF(@is_fraud, '');

SELECT 'dim_users' AS tabla, COUNT(*) AS filas FROM dim_users
UNION ALL SELECT 'dim_cards', COUNT(*) FROM dim_cards
UNION ALL SELECT 'dim_mcc', COUNT(*) FROM dim_mcc
UNION ALL SELECT 'dim_channel', COUNT(*) FROM dim_channel
UNION ALL SELECT 'dim_date', COUNT(*) FROM dim_date
UNION ALL SELECT 'fact_transactions', COUNT(*) FROM fact_transactions;
