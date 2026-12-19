"""Configuración central del proyecto de analítica de fraude."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")

# --- Directorios ---------------------------------------------------------
DATA_RAW = BASE_DIR / "data" / "raw"
DATA_INTERIM = BASE_DIR / "data" / "interim"
DATA_PROCESSED = BASE_DIR / "data" / "processed"
MARTS_DIR = DATA_PROCESSED / "marts"
REPORTS_DIR = BASE_DIR / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
TABLES_DIR = REPORTS_DIR / "tables"
SQL_REPORTS_DIR = REPORTS_DIR / "sql"
MODELS_DIR = BASE_DIR / "models"
POWERBI_DIR = BASE_DIR / "powerbi"
POWERBI_MODEL_DIR = POWERBI_DIR / "modelo_estrella"

# --- Archivos fuente -----------------------------------------------------
RAW_TRANSACTIONS = DATA_RAW / "transactions_data.csv"
RAW_USERS = DATA_RAW / "users_data.csv"
RAW_CARDS = DATA_RAW / "cards_data.csv"
RAW_MCC = DATA_RAW / "mcc_codes.json"
RAW_LABELS = DATA_RAW / "train_fraud_labels.json"

LABELS_PARQUET = DATA_INTERIM / "labels.parquet"
TRANSACTIONS_PARQUET = DATA_INTERIM / "transactions_clean.parquet"
TRANSACTIONS_SQL_CSV = DATA_INTERIM / "fact_transactions.csv"

DIM_USERS_CSV = DATA_PROCESSED / "dim_users.csv"
DIM_CARDS_CSV = DATA_PROCESSED / "dim_cards.csv"
DIM_MCC_CSV = DATA_PROCESSED / "dim_mcc.csv"
DIM_DATE_CSV = DATA_PROCESSED / "dim_date.csv"
DIM_CHANNEL_CSV = DATA_PROCESSED / "dim_channel.csv"

# --- Parámetros ----------------------------------------------------------
SEED = 42
DUCKDB_THREADS = int(os.getenv("DUCKDB_THREADS", "6"))
SQLSERVER_SERVER = os.getenv("SQLSERVER_SERVER", r".\SQLEXPRESS")
SQLSERVER_DATABASE = os.getenv("SQLSERVER_DATABASE", "FraudAnalytics")

MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "fraud_analytics")

# Tamaño de la muestra de hecho para el modelo CSV de Power BI (no requiere BD)
POWERBI_FACT_SAMPLE_ROWS = 100_000
