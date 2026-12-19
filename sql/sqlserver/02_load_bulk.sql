/* =========================================================================
   Script: 02_load_bulk.sql -> carga dimensiones y hechos con BULK INSERT
   Requiere pasar las variables DimDir y FactDir:
     sqlcmd -S .\SQLEXPRESS -E -C -b ^
       -v DimDir="C:\ruta\data\processed" ^
       -v FactDir="C:\ruta\data\interim" ^
       -i sql\sqlserver\02_load_bulk.sql
   Nota: el CSV de hechos usa FORMAT='CSV' (soporta comillas y campos vacíos -> NULL).
   ========================================================================= */

USE FraudAnalytics;
GO

TRUNCATE TABLE dbo.fact_transactions;
TRUNCATE TABLE dbo.dim_date;
TRUNCATE TABLE dbo.dim_channel;
TRUNCATE TABLE dbo.dim_mcc;
TRUNCATE TABLE dbo.dim_cards;
TRUNCATE TABLE dbo.dim_users;
GO

PRINT 'Cargando dim_users...';
BULK INSERT dbo.dim_users
FROM '$(DimDir)\dim_users.csv'
WITH (FORMAT = 'CSV', FIRSTROW = 2, ROWTERMINATOR = '0x0a', TABLOCK, CODEPAGE = '65001');

PRINT 'Cargando dim_cards...';
BULK INSERT dbo.dim_cards
FROM '$(DimDir)\dim_cards.csv'
WITH (FORMAT = 'CSV', FIRSTROW = 2, ROWTERMINATOR = '0x0a', TABLOCK, CODEPAGE = '65001');

PRINT 'Cargando dim_mcc...';
BULK INSERT dbo.dim_mcc
FROM '$(DimDir)\dim_mcc.csv'
WITH (FORMAT = 'CSV', FIRSTROW = 2, ROWTERMINATOR = '0x0a', TABLOCK, CODEPAGE = '65001');

PRINT 'Cargando dim_channel...';
BULK INSERT dbo.dim_channel
FROM '$(DimDir)\dim_channel.csv'
WITH (FORMAT = 'CSV', FIRSTROW = 2, ROWTERMINATOR = '0x0a', TABLOCK, CODEPAGE = '65001');

PRINT 'Cargando dim_date...';
BULK INSERT dbo.dim_date
FROM '$(DimDir)\dim_date.csv'
WITH (FORMAT = 'CSV', FIRSTROW = 2, ROWTERMINATOR = '0x0a', TABLOCK, CODEPAGE = '65001');

PRINT 'Cargando fact_transactions (13.3M filas, puede tardar unos minutos)...';
BULK INSERT dbo.fact_transactions
FROM '$(FactDir)\fact_transactions.csv'
WITH (FORMAT = 'CSV', FIRSTROW = 2, ROWTERMINATOR = '0x0a', TABLOCK, CODEPAGE = '65001');

PRINT 'Conteo de filas cargadas:';
SELECT 'dim_users' AS tabla, COUNT(*) AS filas FROM dbo.dim_users
UNION ALL SELECT 'dim_cards', COUNT(*) FROM dbo.dim_cards
UNION ALL SELECT 'dim_mcc', COUNT(*) FROM dbo.dim_mcc
UNION ALL SELECT 'dim_channel', COUNT(*) FROM dbo.dim_channel
UNION ALL SELECT 'dim_date', COUNT(*) FROM dbo.dim_date
UNION ALL SELECT 'fact_transactions', COUNT(*) FROM dbo.fact_transactions;
GO
