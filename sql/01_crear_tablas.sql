/* ============================================================================
   01_crear_tablas.sql
   Proyecto: Análisis de fraude en transacciones con tarjeta
   Motor: SQL Server (Express)

   Crea la base FraudAnalytics, carga los archivos de data/clean/ con
   BULK INSERT y deja las tablas listas para consultar.

   Ejecutar desde la raíz del proyecto:
       sqlcmd -S .\SQLEXPRESS -E -C -i sql\01_crear_tablas.sql

   Nota: la ruta de los CSV es la de esta máquina. Si ejecutas el proyecto en
   otra carpeta, cambia las rutas de los BULK INSERT (busca "data\clean").
   ============================================================================ */

USE master;
GO

IF DB_ID(N'FraudAnalytics') IS NULL
    CREATE DATABASE FraudAnalytics;
GO

USE FraudAnalytics;
GO

/* ----------------------------------------------------------------------------
   Tablas (sin restricciones todavía: se agregan después de la carga, que así
   es más rápida para 13,3 millones de filas)
   ---------------------------------------------------------------------------- */

DROP TABLE IF EXISTS dbo.transactions;
DROP TABLE IF EXISTS dbo.cards;
DROP TABLE IF EXISTS dbo.users;
DROP TABLE IF EXISTS dbo.mcc_codes;
DROP TABLE IF EXISTS dbo.channels;
DROP TABLE IF EXISTS dbo.dates;
GO

CREATE TABLE dbo.users (
    client_id          INT          NOT NULL,
    current_age        TINYINT      NOT NULL,
    retirement_age     TINYINT      NOT NULL,
    birth_year         SMALLINT     NOT NULL,
    birth_month        TINYINT      NOT NULL,
    gender             VARCHAR(10)  NOT NULL,
    address            VARCHAR(100) NOT NULL,
    latitude           DECIMAL(9,6) NOT NULL,
    longitude          DECIMAL(9,6) NOT NULL,
    per_capita_income  INT          NOT NULL,
    yearly_income      INT          NOT NULL,
    total_debt         INT          NOT NULL,
    credit_score       SMALLINT     NOT NULL,
    num_credit_cards   TINYINT      NOT NULL,
    age_group          VARCHAR(10)  NOT NULL
);

CREATE TABLE dbo.cards (
    card_id               INT         NOT NULL,
    client_id             INT         NOT NULL,
    card_brand            VARCHAR(20) NOT NULL,
    card_type             VARCHAR(20) NOT NULL,
    has_chip              VARCHAR(3)  NOT NULL,
    num_cards_issued      TINYINT     NOT NULL,
    credit_limit          INT         NOT NULL,
    acct_open_date        DATE        NOT NULL,
    expires               DATE        NOT NULL,
    year_pin_last_changed SMALLINT    NOT NULL
);

CREATE TABLE dbo.mcc_codes (
    mcc         INT          NOT NULL,
    descripcion VARCHAR(120) NOT NULL
);

CREATE TABLE dbo.channels (
    use_chip      VARCHAR(25) NOT NULL,
    channel_group VARCHAR(12) NOT NULL,
    channel_label VARCHAR(25) NOT NULL
);

CREATE TABLE dbo.dates (
    full_date   DATE        NOT NULL,
    year        SMALLINT    NOT NULL,
    quarter     TINYINT     NOT NULL,
    month       TINYINT     NOT NULL,
    month_name  VARCHAR(10) NOT NULL,
    day         TINYINT     NOT NULL,
    day_of_week TINYINT     NOT NULL,
    day_name    VARCHAR(10) NOT NULL,
    is_weekend  TINYINT     NOT NULL
);

CREATE TABLE dbo.transactions (
    transaction_id   BIGINT        NOT NULL,
    transaction_date DATETIME2(0)  NOT NULL,
    client_id        INT           NOT NULL,
    card_id          INT           NOT NULL,
    amount           DECIMAL(10,2) NOT NULL,
    use_chip         VARCHAR(25)   NOT NULL,
    merchant_id      INT           NOT NULL,
    merchant_city    VARCHAR(60)   NOT NULL,
    merchant_state   VARCHAR(20)   NULL,     -- solo estados de EE. UU.; NULL si es online o internacional
    merchant_country VARCHAR(50)   NULL,     -- NULL si es online (sin ubicación)
    zip              VARCHAR(10)   NULL,
    mcc              INT           NOT NULL,
    error            VARCHAR(100)  NULL,
    is_fraud         TINYINT       NULL,     -- 1 = fraude, 0 = no fraude, NULL = sin etiqueta
    fraud_label      VARCHAR(12)   NOT NULL
);
GO

/* ----------------------------------------------------------------------------
   Carga de archivos con BULK INSERT
   Los CSV están en UTF-8, con salto de línea \n, encabezado en la fila 1 y
   comillas solo cuando el texto las necesita (por ejemplo, errores con coma).
   KEEPNULLS convierte las celdas vacías en NULL.
   ---------------------------------------------------------------------------- */

BULK INSERT dbo.users
FROM 'C:\Users\ASUS\Documents\VS code\Data Analysis\Proyecto 3\data\clean\users_clean.csv'
WITH (FORMAT = 'CSV', FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a',
      FIELDQUOTE = '"', CODEPAGE = '65001', KEEPNULLS, TABLOCK);

BULK INSERT dbo.cards
FROM 'C:\Users\ASUS\Documents\VS code\Data Analysis\Proyecto 3\data\clean\cards_clean.csv'
WITH (FORMAT = 'CSV', FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a',
      FIELDQUOTE = '"', CODEPAGE = '65001', KEEPNULLS, TABLOCK);

BULK INSERT dbo.mcc_codes
FROM 'C:\Users\ASUS\Documents\VS code\Data Analysis\Proyecto 3\data\clean\mcc_codes.csv'
WITH (FORMAT = 'CSV', FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a',
      FIELDQUOTE = '"', CODEPAGE = '65001', KEEPNULLS, TABLOCK);

BULK INSERT dbo.channels
FROM 'C:\Users\ASUS\Documents\VS code\Data Analysis\Proyecto 3\data\clean\channels.csv'
WITH (FORMAT = 'CSV', FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a',
      FIELDQUOTE = '"', CODEPAGE = '65001', KEEPNULLS, TABLOCK);

BULK INSERT dbo.dates
FROM 'C:\Users\ASUS\Documents\VS code\Data Analysis\Proyecto 3\data\clean\dates.csv'
WITH (FORMAT = 'CSV', FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a',
      FIELDQUOTE = '"', CODEPAGE = '65001', KEEPNULLS, TABLOCK);

-- Tabla de hechos: 13.305.915 filas (~1,2 GB). Puede tardar unos minutos.
BULK INSERT dbo.transactions
FROM 'C:\Users\ASUS\Documents\VS code\Data Analysis\Proyecto 3\data\clean\transactions_clean.csv'
WITH (FORMAT = 'CSV', FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a',
      FIELDQUOTE = '"', CODEPAGE = '65001', KEEPNULLS, TABLOCK);
GO

/* ----------------------------------------------------------------------------
   Llaves primarias, llaves foráneas e índices
   ---------------------------------------------------------------------------- */

ALTER TABLE dbo.users     ADD CONSTRAINT PK_users     PRIMARY KEY CLUSTERED (client_id);
ALTER TABLE dbo.cards     ADD CONSTRAINT PK_cards     PRIMARY KEY CLUSTERED (card_id);
ALTER TABLE dbo.mcc_codes ADD CONSTRAINT PK_mcc_codes PRIMARY KEY CLUSTERED (mcc);
ALTER TABLE dbo.channels  ADD CONSTRAINT PK_channels  PRIMARY KEY CLUSTERED (use_chip);
ALTER TABLE dbo.dates     ADD CONSTRAINT PK_dates     PRIMARY KEY CLUSTERED (full_date);
ALTER TABLE dbo.transactions ADD CONSTRAINT PK_transactions PRIMARY KEY CLUSTERED (transaction_id);
GO

ALTER TABLE dbo.cards ADD CONSTRAINT FK_cards_users
    FOREIGN KEY (client_id) REFERENCES dbo.users (client_id);

ALTER TABLE dbo.transactions ADD CONSTRAINT FK_transactions_users
    FOREIGN KEY (client_id) REFERENCES dbo.users (client_id);
ALTER TABLE dbo.transactions ADD CONSTRAINT FK_transactions_cards
    FOREIGN KEY (card_id) REFERENCES dbo.cards (card_id);
ALTER TABLE dbo.transactions ADD CONSTRAINT FK_transactions_mcc
    FOREIGN KEY (mcc) REFERENCES dbo.mcc_codes (mcc);
ALTER TABLE dbo.transactions ADD CONSTRAINT FK_transactions_channel
    FOREIGN KEY (use_chip) REFERENCES dbo.channels (use_chip);
ALTER TABLE dbo.transactions ADD CONSTRAINT CK_transactions_fraude
    CHECK (is_fraud IN (0, 1));   -- NULL (sin etiqueta) también pasa
GO

-- Índices para las consultas más frecuentes (fecha, cliente, categoría, canal y país)
CREATE INDEX IX_transactions_fecha   ON dbo.transactions (transaction_date) INCLUDE (amount, is_fraud);
CREATE INDEX IX_transactions_cliente ON dbo.transactions (client_id)        INCLUDE (amount, is_fraud);
CREATE INDEX IX_transactions_mcc     ON dbo.transactions (mcc)              INCLUDE (amount, is_fraud);
CREATE INDEX IX_transactions_canal   ON dbo.transactions (use_chip)         INCLUDE (amount, is_fraud);
CREATE INDEX IX_transactions_pais    ON dbo.transactions (merchant_country) INCLUDE (amount, is_fraud);
GO

/* ----------------------------------------------------------------------------
   Verificación de la carga
   ---------------------------------------------------------------------------- */

SELECT 'transactions' AS tabla, COUNT(*) AS filas FROM dbo.transactions
UNION ALL SELECT 'users',     COUNT(*) FROM dbo.users
UNION ALL SELECT 'cards',     COUNT(*) FROM dbo.cards
UNION ALL SELECT 'mcc_codes', COUNT(*) FROM dbo.mcc_codes
UNION ALL SELECT 'channels',  COUNT(*) FROM dbo.channels
UNION ALL SELECT 'dates',     COUNT(*) FROM dbo.dates;
GO

SELECT
    COUNT(*)               AS transacciones,
    COUNT(is_fraud)        AS etiquetadas,
    CAST(SUM(is_fraud) AS INT) AS fraudes,
    MIN(transaction_date)  AS primera_fecha,
    MAX(transaction_date)  AS ultima_fecha
FROM dbo.transactions;
GO
