/* =========================================================================
   Script: 03_indexes_constraints.sql
   Crea PK, índices, claves foráneas y restricciones de integridad.
   Ejecutar después de 02_load_bulk.sql.
   ========================================================================= */

USE FraudAnalytics;
GO

-- Los índices filtrados (IX_fact_fraude) y las vistas indexadas exigen estas opciones de sesión.
SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
SET ANSI_PADDING ON;
SET ANSI_WARNINGS ON;
SET ARITHABORT ON;
SET CONCAT_NULL_YIELDS_NULL ON;
SET NUMERIC_ROUNDABORT OFF;
GO

IF NOT EXISTS (SELECT 1 FROM sys.key_constraints WHERE name = 'PK_fact_transactions')
BEGIN
    PRINT 'Creando PK_fact_transactions...';
    ALTER TABLE dbo.fact_transactions
        ADD CONSTRAINT PK_fact_transactions PRIMARY KEY CLUSTERED (id);
END
GO

IF OBJECT_ID('dbo.CK_fact_etiqueta_coherente', 'C') IS NULL
BEGIN
    ALTER TABLE dbo.fact_transactions WITH CHECK
        ADD CONSTRAINT CK_fact_etiqueta_coherente CHECK (
            (is_labeled = 1 AND is_fraud IS NOT NULL) OR
            (is_labeled = 0 AND is_fraud IS NULL)
        );
END
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_fact_txn_date' AND object_id = OBJECT_ID('dbo.fact_transactions'))
    CREATE NONCLUSTERED INDEX IX_fact_txn_date
        ON dbo.fact_transactions (txn_date)
        INCLUDE (amount, is_fraud, is_labeled, use_chip, client_id);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_fact_client' AND object_id = OBJECT_ID('dbo.fact_transactions'))
    CREATE NONCLUSTERED INDEX IX_fact_client
        ON dbo.fact_transactions (client_id)
        INCLUDE (txn_date, amount, is_fraud, is_labeled, mcc);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_fact_mcc' AND object_id = OBJECT_ID('dbo.fact_transactions'))
    CREATE NONCLUSTERED INDEX IX_fact_mcc
        ON dbo.fact_transactions (mcc)
        INCLUDE (amount, is_fraud, is_labeled);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_fact_channel' AND object_id = OBJECT_ID('dbo.fact_transactions'))
    CREATE NONCLUSTERED INDEX IX_fact_channel
        ON dbo.fact_transactions (use_chip)
        INCLUDE (amount, is_fraud, is_labeled);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_fact_fraude' AND object_id = OBJECT_ID('dbo.fact_transactions'))
    CREATE NONCLUSTERED INDEX IX_fact_fraude
        ON dbo.fact_transactions (client_id, txn_date)
        INCLUDE (amount, mcc, use_chip, merchant_state)
        WHERE is_fraud = 1;
GO

IF OBJECT_ID('dbo.FK_fact_client', 'F') IS NULL
    ALTER TABLE dbo.fact_transactions WITH CHECK
        ADD CONSTRAINT FK_fact_client FOREIGN KEY (client_id) REFERENCES dbo.dim_users (id);
GO

IF OBJECT_ID('dbo.FK_fact_card', 'F') IS NULL
    ALTER TABLE dbo.fact_transactions WITH CHECK
        ADD CONSTRAINT FK_fact_card FOREIGN KEY (card_id) REFERENCES dbo.dim_cards (id);
GO

IF OBJECT_ID('dbo.FK_fact_mcc', 'F') IS NULL
    ALTER TABLE dbo.fact_transactions WITH CHECK
        ADD CONSTRAINT FK_fact_mcc FOREIGN KEY (mcc) REFERENCES dbo.dim_mcc (mcc);
GO

IF OBJECT_ID('dbo.FK_fact_channel', 'F') IS NULL
    ALTER TABLE dbo.fact_transactions WITH CHECK
        ADD CONSTRAINT FK_fact_channel FOREIGN KEY (use_chip) REFERENCES dbo.dim_channel (use_chip);
GO

-- Estadísticas para el optimizador
UPDATE STATISTICS dbo.fact_transactions;
GO

PRINT 'Índices y restricciones creados correctamente.';
GO
