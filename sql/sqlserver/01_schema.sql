/* =========================================================================
   Proyecto: Analítica de Fraude en Transacciones con Tarjeta
   Motor: Microsoft SQL Server (probado en SQL Server 2025 Express)
   Script: 01_schema.sql  -> crea base de datos, dimensiones y tabla de hechos
   Ejecutar: sqlcmd -S .\SQLEXPRESS -E -C -i sql\sqlserver\01_schema.sql
   ========================================================================= */

IF DB_ID(N'FraudAnalytics') IS NULL
BEGIN
    CREATE DATABASE FraudAnalytics;
END
GO

USE FraudAnalytics;
GO

-- Borrado en orden inverso a las dependencias (idempotente)
DROP TABLE IF EXISTS dbo.fact_transactions;
DROP TABLE IF EXISTS dbo.dim_date;
DROP TABLE IF EXISTS dbo.dim_channel;
DROP TABLE IF EXISTS dbo.dim_mcc;
DROP TABLE IF EXISTS dbo.dim_cards;
DROP TABLE IF EXISTS dbo.dim_users;
GO

CREATE TABLE dbo.dim_users (
    id                INT           NOT NULL CONSTRAINT PK_dim_users PRIMARY KEY,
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
    age_group         VARCHAR(10)   NOT NULL
);
GO

CREATE TABLE dbo.dim_cards (
    id                    INT           NOT NULL CONSTRAINT PK_dim_cards PRIMARY KEY,
    client_id             INT           NOT NULL,
    card_brand            VARCHAR(20)   NOT NULL,
    card_type             VARCHAR(30)   NOT NULL,
    card_last4            CHAR(4)       NOT NULL,
    expires               VARCHAR(7)    NOT NULL,
    has_chip              BIT           NOT NULL,
    num_cards_issued      TINYINT       NOT NULL,
    credit_limit          DECIMAL(12,2) NOT NULL,
    acct_open_date        DATE          NOT NULL,
    acct_open_year        SMALLINT      NOT NULL,
    year_pin_last_changed SMALLINT      NOT NULL,
    card_on_dark_web      BIT           NOT NULL
);
GO

CREATE TABLE dbo.dim_mcc (
    mcc             INT          NOT NULL CONSTRAINT PK_dim_mcc PRIMARY KEY,
    mcc_description VARCHAR(200) NOT NULL
);
GO

CREATE TABLE dbo.dim_channel (
    use_chip      VARCHAR(30) NOT NULL CONSTRAINT PK_dim_channel PRIMARY KEY,
    channel_group VARCHAR(20) NOT NULL,
    channel_label VARCHAR(40) NOT NULL
);
GO

CREATE TABLE dbo.dim_date (
    full_date   DATE         NOT NULL CONSTRAINT PK_dim_date PRIMARY KEY,
    year        SMALLINT     NOT NULL,
    quarter     TINYINT      NOT NULL,
    month       TINYINT      NOT NULL,
    month_name  VARCHAR(12)  NOT NULL,
    day         TINYINT      NOT NULL,
    day_of_week TINYINT      NOT NULL,
    day_name    VARCHAR(12)  NOT NULL,
    is_weekend  BIT          NOT NULL
);
GO

-- Tabla de hechos SIN restricciones ni índices secundarios para carga masiva rápida.
-- La PK, los índices y las FK se crean después en 03_indexes_constraints.sql.
CREATE TABLE dbo.fact_transactions (
    id             BIGINT        NOT NULL,
    txn_date       DATETIME2(0)  NOT NULL,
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
    is_fraud       BIT           NULL,
    is_labeled     BIT           NOT NULL
);
GO

PRINT 'Esquema FraudAnalytics creado correctamente.';
GO
