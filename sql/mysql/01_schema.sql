/* =========================================================================
   Proyecto: Analítica de Fraude en Transacciones con Tarjeta
   Motor: MySQL 8+/9+/26+ (InnoDB, utf8mb4)
   Script: 01_schema.sql -> crea base de datos, dimensiones y hechos
   ========================================================================= */

CREATE DATABASE IF NOT EXISTS fraud_analytics
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE fraud_analytics;

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS fact_transactions;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_channel;
DROP TABLE IF EXISTS dim_mcc;
DROP TABLE IF EXISTS dim_cards;
DROP TABLE IF EXISTS dim_users;
SET FOREIGN_KEY_CHECKS = 1;

CREATE TABLE dim_users (
    id                INT           NOT NULL,
    current_age       TINYINT       NOT NULL,
    retirement_age    TINYINT       NOT NULL,
    birth_year        SMALLINT      NOT NULL,
    birth_month       TINYINT       NOT NULL,
    gender            VARCHAR(10)   NOT NULL,
    address           VARCHAR(200)  NOT NULL,
    latitude          DECIMAL(9,4)  NOT NULL,
    longitude         DECIMAL(9,4)  NOT NULL,
    per_capita_income DECIMAL(12,2) NOT NULL,
    yearly_income     DECIMAL(12,2) NOT NULL,
    total_debt        DECIMAL(14,2) NOT NULL,
    credit_score      SMALLINT      NOT NULL,
    num_credit_cards  TINYINT       NOT NULL,
    debt_to_income    DECIMAL(10,4) NULL,
    age_group         VARCHAR(10)   NOT NULL,
    PRIMARY KEY (id)
) ENGINE = InnoDB;

CREATE TABLE dim_cards (
    id                    INT           NOT NULL,
    client_id             INT           NOT NULL,
    card_brand            VARCHAR(20)   NOT NULL,
    card_type             VARCHAR(30)   NOT NULL,
    card_last4            CHAR(4)       NOT NULL,
    expires               VARCHAR(7)    NOT NULL,
    has_chip              TINYINT(1)    NOT NULL,
    num_cards_issued      TINYINT       NOT NULL,
    credit_limit          DECIMAL(12,2) NOT NULL,
    acct_open_date        DATE          NOT NULL,
    acct_open_year        SMALLINT      NOT NULL,
    year_pin_last_changed SMALLINT      NOT NULL,
    card_on_dark_web      TINYINT(1)    NOT NULL,
    PRIMARY KEY (id),
    KEY idx_cards_client (client_id)
) ENGINE = InnoDB;

CREATE TABLE dim_mcc (
    mcc             INT          NOT NULL,
    mcc_description VARCHAR(200) NOT NULL,
    PRIMARY KEY (mcc)
) ENGINE = InnoDB;

CREATE TABLE dim_channel (
    use_chip      VARCHAR(30) NOT NULL,
    channel_group VARCHAR(20) NOT NULL,
    channel_label VARCHAR(40) NOT NULL,
    PRIMARY KEY (use_chip)
) ENGINE = InnoDB;

CREATE TABLE dim_date (
    full_date   DATE        NOT NULL,
    year        SMALLINT    NOT NULL,
    quarter     TINYINT     NOT NULL,
    month       TINYINT     NOT NULL,
    month_name  VARCHAR(12) NOT NULL,
    day         TINYINT     NOT NULL,
    day_of_week TINYINT     NOT NULL,
    day_name    VARCHAR(12) NOT NULL,
    is_weekend  TINYINT(1)  NOT NULL,
    PRIMARY KEY (full_date)
) ENGINE = InnoDB;

-- Tabla de hechos como heap (sin PK ni índices secundarios) para carga rápida.
-- La PK, los índices y las FK se crean en 03_indexes.sql.
CREATE TABLE fact_transactions (
    id             BIGINT        NOT NULL,
    txn_date       DATETIME      NOT NULL,
    client_id      INT           NOT NULL,
    card_id        INT           NOT NULL,
    amount         DECIMAL(12,2) NOT NULL,
    use_chip       VARCHAR(30)   NOT NULL,
    merchant_id    INT           NOT NULL,
    merchant_city  VARCHAR(100)  NULL,
    merchant_state VARCHAR(50)   NULL,
    zip            INT           NULL,
    mcc            INT           NOT NULL,
    errors         VARCHAR(100)  NULL,
    is_fraud       TINYINT(1)    NULL,
    is_labeled     TINYINT(1)    NOT NULL
) ENGINE = InnoDB;
