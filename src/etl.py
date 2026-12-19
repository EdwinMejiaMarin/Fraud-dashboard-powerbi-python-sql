"""Pipeline ETL: datos crudos -> datos limpios, dimensiones, marts y CSV para BI.

Uso:
    python -m src.etl
"""
from __future__ import annotations

import json
import logging
import shutil
import time
from pathlib import Path

import duckdb
import pandas as pd

from src.config import (
    DATA_INTERIM,
    DATA_PROCESSED,
    DIM_CARDS_CSV,
    DIM_CHANNEL_CSV,
    DIM_DATE_CSV,
    DIM_MCC_CSV,
    DIM_USERS_CSV,
    DUCKDB_THREADS,
    LABELS_PARQUET,
    MARTS_DIR,
    POWERBI_FACT_SAMPLE_ROWS,
    POWERBI_MODEL_DIR,
    RAW_CARDS,
    RAW_LABELS,
    RAW_MCC,
    RAW_TRANSACTIONS,
    RAW_USERS,
    RESULTADOS_DIR,
    SEED,
    TRANSACTIONS_PARQUET,
    TRANSACTIONS_SQL_CSV,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("etl")

REQUIRED_RAW_FILES = [RAW_TRANSACTIONS, RAW_USERS, RAW_CARDS, RAW_MCC, RAW_LABELS]


def _sql_path(path: Path) -> str:
    """Devuelve una ruta compatible con SQL de DuckDB (barras normales)."""
    return path.as_posix().replace("'", "''")


def _ensure_dirs() -> None:
    for d in (DATA_INTERIM, DATA_PROCESSED, MARTS_DIR, POWERBI_MODEL_DIR, RESULTADOS_DIR):
        d.mkdir(parents=True, exist_ok=True)
    for f in REQUIRED_RAW_FILES:
        if not f.exists():
            raise FileNotFoundError(
                f"No se encontró {f}. Descarga el dataset y colócalo en data/raw/."
            )


def build_labels() -> int:
    """Convierte train_fraud_labels.json (id -> Yes/No) en un parquet ligero."""
    if LABELS_PARQUET.exists():
        log.info("Etiquetas ya convertidas: %s", LABELS_PARQUET.name)
        return len(pd.read_parquet(LABELS_PARQUET, columns=["id"]))

    t0 = time.time()
    with open(RAW_LABELS, encoding="utf-8") as fh:
        target = json.load(fh)["target"]
    labels = pd.DataFrame(
        {
            "id": pd.Series(list(target.keys()), dtype="int64"),
            "is_fraud": pd.Series(
                [1 if v == "Yes" else 0 for v in target.values()], dtype="int8"
            ),
        }
    )
    labels.to_parquet(LABELS_PARQUET, index=False)
    log.info("Etiquetas convertidas: %s filas (%.1fs)", len(labels), time.time() - t0)
    return len(labels)


def build_dimensions() -> dict[str, pd.DataFrame]:
    """Limpia users/cards/mcc y construye dim_date y dim_channel."""
    # --- MCC ---
    with open(RAW_MCC, encoding="utf-8") as fh:
        mcc_raw = json.load(fh)
    mcc = (
        pd.DataFrame(
            {
                "mcc": [int(k) for k in mcc_raw.keys()],
                "mcc_description": list(mcc_raw.values()),
            }
        )
        .sort_values("mcc")
        .reset_index(drop=True)
    )
    mcc.to_csv(DIM_MCC_CSV, index=False, encoding="utf-8", lineterminator="\n")

    # --- Usuarios ---
    users = pd.read_csv(RAW_USERS)
    for col in ("per_capita_income", "yearly_income", "total_debt"):
        users[col] = (
            users[col]
            .astype(str)
            .str.replace(r"[$,]", "", regex=True)
            .astype(float)
            .round(2)
        )
    users["debt_to_income"] = (
        users["total_debt"] / users["yearly_income"].replace(0, pd.NA)
    ).round(4)
    users["age_group"] = pd.cut(
        users["current_age"],
        bins=[17, 29, 44, 59, 74, 200],
        labels=["18-29", "30-44", "45-59", "60-74", "75+"],
    ).astype(str)
    users = users[
        [
            "id",
            "current_age",
            "retirement_age",
            "birth_year",
            "birth_month",
            "gender",
            "address",
            "latitude",
            "longitude",
            "per_capita_income",
            "yearly_income",
            "total_debt",
            "credit_score",
            "num_credit_cards",
            "debt_to_income",
            "age_group",
        ]
    ]
    users.to_csv(DIM_USERS_CSV, index=False, encoding="utf-8", lineterminator="\n")

    # --- Tarjetas (sin PAN ni CVV: datos sensibles fuera del repositorio) ---
    cards = pd.read_csv(RAW_CARDS, dtype={"card_number": str, "cvv": str})
    cards["card_last4"] = cards["card_number"].str[-4:]
    cards["credit_limit"] = (
        cards["credit_limit"]
        .astype(str)
        .str.replace(r"[$,]", "", regex=True)
        .astype(float)
        .round(2)
    )
    cards["has_chip"] = cards["has_chip"].map({"YES": 1, "NO": 0}).astype(int)
    cards["card_on_dark_web"] = (
        cards["card_on_dark_web"].map({"Yes": 1, "No": 0}).fillna(0).astype(int)
    )
    open_dt = pd.to_datetime(cards["acct_open_date"], format="%m/%Y")
    cards["acct_open_date"] = open_dt.dt.strftime("%Y-%m-01")
    cards["acct_open_year"] = open_dt.dt.year.astype(int)
    cards = cards.drop(columns=["card_number", "cvv"])
    cards = cards[
        [
            "id",
            "client_id",
            "card_brand",
            "card_type",
            "card_last4",
            "expires",
            "has_chip",
            "num_cards_issued",
            "credit_limit",
            "acct_open_date",
            "acct_open_year",
            "year_pin_last_changed",
            "card_on_dark_web",
        ]
    ]
    cards.to_csv(DIM_CARDS_CSV, index=False, encoding="utf-8", lineterminator="\n")

    # --- Calendario ---
    dates = pd.date_range("2010-01-01", "2019-12-31", freq="D")
    month_names = [
        "enero", "febrero", "marzo", "abril", "mayo", "junio",
        "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
    ]
    day_names = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
    dim_date = pd.DataFrame(
        {
            "full_date": dates.strftime("%Y-%m-%d"),
            "year": dates.year.astype(int),
            "quarter": dates.quarter.astype(int),
            "month": dates.month.astype(int),
            "month_name": [month_names[m - 1] for m in dates.month],
            "day": dates.day.astype(int),
            "day_of_week": (dates.dayofweek + 1).astype(int),
            "day_name": [day_names[d] for d in dates.dayofweek],
            "is_weekend": (dates.dayofweek >= 5).astype(int),
        }
    )
    dim_date.to_csv(DIM_DATE_CSV, index=False, encoding="utf-8", lineterminator="\n")

    # --- Canales ---
    dim_channel = pd.DataFrame(
        [
            {"use_chip": "Swipe Transaction", "channel_group": "Presencial", "channel_label": "Presencial - Banda"},
            {"use_chip": "Chip Transaction", "channel_group": "Presencial", "channel_label": "Presencial - Chip"},
            {"use_chip": "Online Transaction", "channel_group": "Online", "channel_label": "Online"},
        ]
    )
    dim_channel.to_csv(DIM_CHANNEL_CSV, index=False, encoding="utf-8", lineterminator="\n")

    log.info(
        "Dimensiones listas: users=%s cards=%s mcc=%s date=%s",
        len(users), len(cards), len(mcc), len(dim_date),
    )
    return {"users": users, "cards": cards, "mcc": mcc, "date": dim_date, "channel": dim_channel}


def build_clean_transactions(con: duckdb.DuckDBPyConnection) -> None:
    """Crea la tabla limpia de transacciones en parquet y el CSV para SQL Server."""
    if TRANSACTIONS_PARQUET.exists() and TRANSACTIONS_SQL_CSV.exists():
        log.info("Transacciones limpias ya generadas; se reutilizan.")
        con.execute(
            f"CREATE VIEW transactions_clean AS SELECT * FROM read_parquet('{_sql_path(TRANSACTIONS_PARQUET)}')"
        )
        return

    t0 = time.time()
    raw_csv = _sql_path(RAW_TRANSACTIONS)
    labels_pq = _sql_path(LABELS_PARQUET)
    log.info("Leyendo y limpiando %s (~1.25 GB)...", RAW_TRANSACTIONS.name)
    con.execute(
        f"""
        CREATE OR REPLACE VIEW raw_transactions AS
        SELECT * FROM read_csv(
            '{raw_csv}',
            header = true,
            quote = '"',
            escape = '"',
            sample_size = 200000,
            types = {{
                'id': 'BIGINT', 'date': 'TIMESTAMP', 'client_id': 'BIGINT',
                'card_id': 'BIGINT', 'amount': 'VARCHAR', 'use_chip': 'VARCHAR',
                'merchant_id': 'BIGINT', 'merchant_city': 'VARCHAR',
                'merchant_state': 'VARCHAR', 'zip': 'DOUBLE', 'mcc': 'BIGINT',
                'errors': 'VARCHAR'
            }}
        )
        """
    )
    con.execute(
        f"CREATE OR REPLACE VIEW labels AS SELECT * FROM read_parquet('{labels_pq}')"
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE transactions_clean AS
        SELECT
            t.id,
            t.date AS txn_date,
            CAST(t.client_id AS INT) AS client_id,
            CAST(t.card_id AS INT) AS card_id,
            CAST(REPLACE(t.amount, '$', '') AS DECIMAL(12, 2)) AS amount,
            t.use_chip,
            CAST(t.merchant_id AS INT) AS merchant_id,
            NULLIF(TRIM(t.merchant_city), '') AS merchant_city,
            NULLIF(TRIM(t.merchant_state), '') AS merchant_state,
            CAST(t.zip AS INT) AS zip,
            CAST(t.mcc AS INT) AS mcc,
            NULLIF(TRIM(t.errors), '') AS errors,
            CAST(l.is_fraud AS TINYINT) AS is_fraud,
            CASE WHEN l.id IS NULL THEN 0 ELSE 1 END AS is_labeled
        FROM raw_transactions t
        LEFT JOIN labels l ON t.id = l.id
        """
    )
    n = con.execute("SELECT COUNT(*) FROM transactions_clean").fetchone()[0]
    log.info("Transacciones limpias: %s filas (%.1fs)", f"{n:,}", time.time() - t0)

    t1 = time.time()
    con.execute(
        f"COPY transactions_clean TO '{_sql_path(TRANSACTIONS_PARQUET)}' "
        "(FORMAT PARQUET, COMPRESSION ZSTD)"
    )
    log.info("Parquet generado (%.1fs)", time.time() - t1)

    t2 = time.time()
    con.execute(
        f"COPY transactions_clean TO '{_sql_path(TRANSACTIONS_SQL_CSV)}' "
        "(HEADER, DELIMITER ',', QUOTE '\"', ESCAPE '\"')"
    )
    log.info("CSV para SQL Server generado (%.1fs)", time.time() - t2)


def _save_mart(
    con: duckdb.DuckDBPyConnection, name: str, query: str, *, to_bi: bool = True
) -> pd.DataFrame:
    df = con.execute(query).fetchdf()
    out = MARTS_DIR / f"{name}.csv"
    df.to_csv(out, index=False, encoding="utf-8", lineterminator="\n")
    if to_bi:
        POWERBI_MODEL_DIR.mkdir(parents=True, exist_ok=True)
        shutil.copy2(out, POWERBI_MODEL_DIR / out.name)
    log.info("Mart %-28s %6s filas -> %s", name, f"{len(df):,}", out.relative_to(DATA_PROCESSED.parent.parent))
    return df


def build_marts(con: duckdb.DuckDBPyConnection) -> None:
    """Genera los marts agregados (CSV) usados por notebooks y Power BI."""
    # Vistas de dimensiones para enriquecer agregados
    for name, path in (
        ("dim_mcc", DIM_MCC_CSV),
        ("dim_users", DIM_USERS_CSV),
        ("dim_cards", DIM_CARDS_CSV),
        ("dim_channel", DIM_CHANNEL_CSV),
    ):
        con.execute(
            f"CREATE OR REPLACE VIEW {name} AS SELECT * FROM read_csv_auto('{_sql_path(path)}', header=true)"
        )

    _save_mart(
        con,
        "mart_kpis",
        """
        SELECT
            COUNT(*) AS total_transacciones,
            SUM(is_labeled) AS transacciones_etiquetadas,
            ROUND(AVG(is_labeled) * 100, 2) AS cobertura_etiquetas_pct,
            SUM(is_fraud) AS fraudes,
            ROUND(SUM(is_fraud) * 100.0 / NULLIF(SUM(is_labeled), 0), 4) AS tasa_fraude_pct,
            ROUND(SUM(amount), 2) AS monto_total,
            ROUND(SUM(amount) FILTER (WHERE is_labeled = 1), 2) AS monto_etiquetado,
            ROUND(SUM(amount) FILTER (WHERE is_fraud = 1), 2) AS monto_fraudulento,
            ROUND(
                SUM(amount) FILTER (WHERE is_fraud = 1) * 100.0
                / NULLIF(SUM(amount) FILTER (WHERE is_labeled = 1), 0), 4
            ) AS tasa_fraude_monto_pct,
            ROUND(AVG(amount), 2) AS ticket_promedio,
            ROUND(AVG(amount) FILTER (WHERE is_fraud = 1), 2) AS ticket_promedio_fraude,
            ROUND(AVG(amount) FILTER (WHERE is_fraud = 0), 2) AS ticket_promedio_no_fraude,
            COUNT(DISTINCT client_id) AS clientes_activos,
            COUNT(DISTINCT card_id) AS tarjetas_activas,
            COUNT(DISTINCT merchant_id) AS comercios_unicos,
            MIN(txn_date) AS fecha_min,
            MAX(txn_date) AS fecha_max,
            SUM(CASE WHEN is_fraud = 1 AND use_chip = 'Online Transaction' THEN 1 ELSE 0 END) AS fraudes_online,
            ROUND(
                SUM(CASE WHEN is_fraud = 1 AND use_chip = 'Online Transaction' THEN 1 ELSE 0 END)
                * 100.0 / NULLIF(SUM(is_fraud), 0), 2
            ) AS pct_fraudes_online,
            ROUND(
                SUM(CASE WHEN is_fraud = 1 AND use_chip = 'Online Transaction' THEN 1 ELSE 0 END)
                * 100.0 / NULLIF(SUM(CASE WHEN use_chip = 'Online Transaction' THEN is_labeled ELSE 0 END), 0), 4
            ) AS tasa_fraude_online_pct,
            ROUND(
                SUM(CASE WHEN is_fraud = 1 AND use_chip <> 'Online Transaction' THEN 1 ELSE 0 END)
                * 100.0 / NULLIF(SUM(CASE WHEN use_chip <> 'Online Transaction' THEN is_labeled ELSE 0 END), 0), 4
            ) AS tasa_fraude_presencial_pct,
            SUM(CASE WHEN is_fraud = 1 AND merchant_state IS NOT NULL
                     AND NOT regexp_matches(merchant_state, '^[A-Z]{2}$') THEN 1 ELSE 0 END) AS fraudes_internacionales,
            ROUND(
                SUM(CASE WHEN is_fraud = 1 AND merchant_state IS NOT NULL
                         AND NOT regexp_matches(merchant_state, '^[A-Z]{2}$') THEN 1 ELSE 0 END)
                * 100.0 / NULLIF(SUM(is_fraud), 0), 2
            ) AS pct_fraudes_internacional,
            ROUND(
                SUM(CASE WHEN is_fraud = 1 AND merchant_state IS NOT NULL
                         AND NOT regexp_matches(merchant_state, '^[A-Z]{2}$') THEN 1 ELSE 0 END)
                * 100.0 / NULLIF(SUM(CASE WHEN merchant_state IS NOT NULL
                         AND NOT regexp_matches(merchant_state, '^[A-Z]{2}$') THEN is_labeled ELSE 0 END), 0), 4
            ) AS tasa_fraude_internacional_pct
        FROM transactions_clean
        """,
    )

    _save_mart(
        con,
        "mart_fraude_anual",
        """
        SELECT
            EXTRACT(year FROM txn_date)::INT AS anio,
            COUNT(*) AS transacciones,
            COUNT(*) FILTER (WHERE is_labeled = 1) AS etiquetadas,
            SUM(is_fraud) AS fraudes,
            ROUND(SUM(is_fraud) * 100.0 / NULLIF(COUNT(*) FILTER (WHERE is_labeled = 1), 0), 4) AS tasa_fraude_pct,
            ROUND(SUM(amount), 2) AS monto_total,
            ROUND(SUM(amount) FILTER (WHERE is_fraud = 1), 2) AS monto_fraudulento,
            ROUND(AVG(amount) FILTER (WHERE is_fraud = 1), 2) AS ticket_promedio_fraude,
            ROUND(
                SUM(CASE WHEN is_fraud = 1 AND use_chip = 'Online Transaction' THEN 1 ELSE 0 END)
                * 100.0 / NULLIF(SUM(is_fraud), 0), 2
            ) AS pct_fraudes_online
        FROM transactions_clean
        GROUP BY 1 ORDER BY 1
        """,
    )

    _save_mart(
        con,
        "mart_fraude_mensual",
        """
        SELECT
            strftime(txn_date, '%Y-%m') AS periodo,
            EXTRACT(year FROM txn_date)::INT AS anio,
            EXTRACT(month FROM txn_date)::INT AS mes,
            COUNT(*) FILTER (WHERE is_labeled = 1) AS etiquetadas,
            SUM(is_fraud) AS fraudes,
            ROUND(SUM(is_fraud) * 100.0 / NULLIF(COUNT(*) FILTER (WHERE is_labeled = 1), 0), 4) AS tasa_fraude_pct,
            ROUND(SUM(amount) FILTER (WHERE is_fraud = 1), 2) AS monto_fraudulento
        FROM transactions_clean
        GROUP BY 1, 2, 3 ORDER BY 1
        """,
    )

    _save_mart(
        con,
        "mart_fraude_canal",
        """
        SELECT
            c.use_chip AS canal,
            ch.channel_group AS grupo_canal,
            ch.channel_label AS canal_etiqueta,
            COUNT(*) FILTER (WHERE c.is_labeled = 1) AS etiquetadas,
            SUM(c.is_fraud) AS fraudes,
            ROUND(SUM(c.is_fraud) * 100.0 / NULLIF(COUNT(*) FILTER (WHERE c.is_labeled = 1), 0), 4) AS tasa_fraude_pct,
            ROUND(SUM(c.amount) FILTER (WHERE c.is_fraud = 1), 2) AS monto_fraudulento,
            ROUND(AVG(c.amount) FILTER (WHERE c.is_fraud = 1), 2) AS ticket_promedio_fraude
        FROM transactions_clean c
        LEFT JOIN dim_channel ch ON c.use_chip = ch.use_chip
        GROUP BY 1, 2, 3 ORDER BY fraudes DESC
        """,
    )

    _save_mart(
        con,
        "mart_fraude_canal_anual",
        """
        SELECT
            EXTRACT(year FROM c.txn_date)::INT AS anio,
            c.use_chip AS canal,
            ch.channel_label AS canal_etiqueta,
            COUNT(*) FILTER (WHERE c.is_labeled = 1) AS etiquetadas,
            SUM(c.is_fraud) AS fraudes,
            ROUND(SUM(c.is_fraud) * 100.0 / NULLIF(COUNT(*) FILTER (WHERE c.is_labeled = 1), 0), 4) AS tasa_fraude_pct,
            ROUND(SUM(c.amount) FILTER (WHERE c.is_fraud = 1), 2) AS monto_fraudulento
        FROM transactions_clean c
        LEFT JOIN dim_channel ch ON c.use_chip = ch.use_chip
        GROUP BY 1, 2, 3 ORDER BY 1, 2
        """,
    )

    _save_mart(
        con,
        "mart_fraude_mcc",
        """
        SELECT
            c.mcc,
            m.mcc_description AS categoria,
            COUNT(*) FILTER (WHERE c.is_labeled = 1) AS etiquetadas,
            SUM(c.is_fraud) AS fraudes,
            ROUND(SUM(c.is_fraud) * 100.0 / NULLIF(COUNT(*) FILTER (WHERE c.is_labeled = 1), 0), 4) AS tasa_fraude_pct,
            ROUND(SUM(c.amount) FILTER (WHERE c.is_fraud = 1), 2) AS monto_fraudulento,
            ROUND(AVG(c.amount) FILTER (WHERE c.is_fraud = 1), 2) AS ticket_promedio_fraude
        FROM transactions_clean c
        LEFT JOIN dim_mcc m ON c.mcc = m.mcc
        GROUP BY 1, 2 ORDER BY fraudes DESC
        """,
    )

    _save_mart(
        con,
        "mart_fraude_estado",
        """
        SELECT
            COALESCE(merchant_state, 'Sin estado / no presencial') AS estado,
            CASE
                WHEN merchant_state IS NULL THEN 'Sin estado / no presencial'
                WHEN regexp_matches(merchant_state, '^[A-Z]{2}$') THEN 'EE. UU.'
                ELSE 'Internacional'
            END AS region,
            COUNT(*) FILTER (WHERE is_labeled = 1) AS etiquetadas,
            SUM(is_fraud) AS fraudes,
            ROUND(SUM(is_fraud) * 100.0 / NULLIF(COUNT(*) FILTER (WHERE is_labeled = 1), 0), 4) AS tasa_fraude_pct,
            ROUND(SUM(amount) FILTER (WHERE is_fraud = 1), 2) AS monto_fraudulento
        FROM transactions_clean
        GROUP BY 1, 2 ORDER BY fraudes DESC
        """,
    )

    _save_mart(
        con,
        "mart_fraude_hora_dia",
        """
        SELECT
            EXTRACT(hour FROM txn_date)::INT AS hora,
            EXTRACT(dow FROM txn_date)::INT AS dia_semana,
            CASE EXTRACT(dow FROM txn_date)
                WHEN 0 THEN 'Domingo' WHEN 1 THEN 'Lunes' WHEN 2 THEN 'Martes'
                WHEN 3 THEN 'Miércoles' WHEN 4 THEN 'Jueves' WHEN 5 THEN 'Viernes'
                ELSE 'Sábado' END AS dia_nombre,
            COUNT(*) FILTER (WHERE is_labeled = 1) AS etiquetadas,
            SUM(is_fraud) AS fraudes,
            ROUND(SUM(is_fraud) * 100.0 / NULLIF(COUNT(*) FILTER (WHERE is_labeled = 1), 0), 4) AS tasa_fraude_pct,
            ROUND(SUM(amount) FILTER (WHERE is_fraud = 1), 2) AS monto_fraudulento
        FROM transactions_clean
        GROUP BY 1, 2, 3 ORDER BY 2, 1
        """,
    )

    _save_mart(
        con,
        "mart_fraude_monto",
        """
        WITH base AS (
            SELECT *,
                CASE
                    WHEN amount < 0 THEN 'Negativo (devolución)'
                    WHEN amount = 0 THEN 'Cero'
                    WHEN amount < 10 THEN '0-10'
                    WHEN amount < 25 THEN '10-25'
                    WHEN amount < 50 THEN '25-50'
                    WHEN amount < 100 THEN '50-100'
                    WHEN amount < 250 THEN '100-250'
                    WHEN amount < 500 THEN '250-500'
                    ELSE '500+'
                END AS rango_monto,
                CASE
                    WHEN amount < 0 THEN 1 WHEN amount = 0 THEN 2 WHEN amount < 10 THEN 3
                    WHEN amount < 25 THEN 4 WHEN amount < 50 THEN 5 WHEN amount < 100 THEN 6
                    WHEN amount < 250 THEN 7 WHEN amount < 500 THEN 8 ELSE 9
                END AS orden
            FROM transactions_clean
        )
        SELECT
            orden, rango_monto, COUNT(*) FILTER (WHERE is_labeled = 1) AS etiquetadas,
            SUM(is_fraud) AS fraudes,
            ROUND(SUM(is_fraud) * 100.0 / NULLIF(COUNT(*) FILTER (WHERE is_labeled = 1), 0), 4) AS tasa_fraude_pct,
            ROUND(SUM(amount) FILTER (WHERE is_fraud = 1), 2) AS monto_fraudulento
        FROM base GROUP BY 1, 2 ORDER BY 1
        """,
    )

    _save_mart(
        con,
        "mart_fraude_tarjeta",
        """
        SELECT
            k.card_brand AS marca,
            k.card_type AS tipo_tarjeta,
            k.has_chip AS tiene_chip,
            COUNT(*) FILTER (WHERE c.is_labeled = 1) AS etiquetadas,
            SUM(c.is_fraud) AS fraudes,
            ROUND(SUM(c.is_fraud) * 100.0 / NULLIF(COUNT(*) FILTER (WHERE c.is_labeled = 1), 0), 4) AS tasa_fraude_pct,
            ROUND(SUM(c.amount) FILTER (WHERE c.is_fraud = 1), 2) AS monto_fraudulento
        FROM transactions_clean c
        LEFT JOIN dim_cards k ON c.card_id = k.id
        GROUP BY 1, 2, 3 ORDER BY fraudes DESC
        """,
    )

    _save_mart(
        con,
        "mart_fraude_errores",
        """
        SELECT
            COALESCE(errors, 'Sin error') AS error,
            COUNT(*) FILTER (WHERE is_labeled = 1) AS etiquetadas,
            SUM(is_fraud) AS fraudes,
            ROUND(SUM(is_fraud) * 100.0 / NULLIF(COUNT(*) FILTER (WHERE is_labeled = 1), 0), 4) AS tasa_fraude_pct,
            ROUND(SUM(amount) FILTER (WHERE is_fraud = 1), 2) AS monto_fraudulento
        FROM transactions_clean
        GROUP BY 1 ORDER BY fraudes DESC
        """,
    )

    _save_mart(
        con,
        "mart_fraude_demografia",
        """
        SELECT
            u.age_group AS grupo_edad,
            u.gender AS genero,
            COUNT(*) FILTER (WHERE c.is_labeled = 1) AS etiquetadas,
            SUM(c.is_fraud) AS fraudes,
            ROUND(SUM(c.is_fraud) * 100.0 / NULLIF(COUNT(*) FILTER (WHERE c.is_labeled = 1), 0), 4) AS tasa_fraude_pct,
            ROUND(SUM(c.amount) FILTER (WHERE c.is_fraud = 1), 2) AS monto_fraudulento
        FROM transactions_clean c
        LEFT JOIN dim_users u ON c.client_id = u.id
        GROUP BY 1, 2 ORDER BY 1, 2
        """,
    )

    _save_mart(
        con,
        "mart_fraude_cliente",
        """
        SELECT
            c.client_id,
            u.current_age AS edad,
            u.gender AS genero,
            u.age_group AS grupo_edad,
            u.credit_score AS puntaje_credito,
            u.yearly_income AS ingreso_anual,
            u.total_debt AS deuda_total,
            u.debt_to_income AS deuda_ingreso,
            u.num_credit_cards AS num_tarjetas,
            COUNT(*) FILTER (WHERE c.is_labeled = 1) AS etiquetadas,
            SUM(c.is_fraud) AS fraudes,
            ROUND(SUM(c.is_fraud) * 100.0 / NULLIF(COUNT(*) FILTER (WHERE c.is_labeled = 1), 0), 4) AS tasa_fraude_pct,
            ROUND(SUM(c.amount) FILTER (WHERE c.is_fraud = 1), 2) AS monto_fraudulento,
            ROUND(SUM(c.amount), 2) AS monto_total
        FROM transactions_clean c
        LEFT JOIN dim_users u ON c.client_id = u.id
        GROUP BY 1, 2, 3, 4, 5, 6, 7, 8, 9
        ORDER BY fraudes DESC, monto_fraudulento DESC
        """,
    )


def export_powerbi_model(con: duckdb.DuckDBPyConnection) -> None:
    """Copia dimensiones y crea la muestra de hechos para el modelo CSV de Power BI."""
    POWERBI_MODEL_DIR.mkdir(parents=True, exist_ok=True)
    for f in (DIM_USERS_CSV, DIM_CARDS_CSV, DIM_MCC_CSV, DIM_DATE_CSV, DIM_CHANNEL_CSV):
        shutil.copy2(f, POWERBI_MODEL_DIR / f.name)

    sample_csv = POWERBI_MODEL_DIR / "fact_transacciones_muestra.csv"
    con.execute(
        f"""
        COPY (
            SELECT id, txn_date, client_id, card_id, amount, use_chip,
                   merchant_id, merchant_city, merchant_state, zip, mcc, errors,
                   is_fraud, is_labeled
            FROM transactions_clean
            WHERE is_labeled = 1
            ORDER BY hash(id, {SEED})
            LIMIT {POWERBI_FACT_SAMPLE_ROWS}
        ) TO '{_sql_path(sample_csv)}' (HEADER, DELIMITER ',', QUOTE '"', ESCAPE '"')
        """
    )
    log.info("Muestra Power BI: %s filas -> %s", f"{POWERBI_FACT_SAMPLE_ROWS:,}", sample_csv.name)


def build_quality_report(con: duckdb.DuckDBPyConnection) -> None:
    """Genera una tabla de indicadores de calidad de datos."""
    df = con.execute(
        """
        SELECT 'filas_totales' AS indicador, COUNT(*) AS valor FROM transactions_clean
        UNION ALL SELECT 'transacciones_etiquetadas', SUM(is_labeled) FROM transactions_clean
        UNION ALL SELECT 'transacciones_sin_etiqueta', COUNT(*) - SUM(is_labeled) FROM transactions_clean
        UNION ALL SELECT 'fraudes_confirmados', SUM(is_fraud) FROM transactions_clean
        UNION ALL SELECT 'ids_duplicados', COUNT(*) - COUNT(DISTINCT id) FROM transactions_clean
        UNION ALL SELECT 'monto_negativo_transacciones', COUNT(*) FILTER (WHERE amount < 0) FROM transactions_clean
        UNION ALL SELECT 'monto_negativo_fraudes', COUNT(*) FILTER (WHERE amount < 0 AND is_fraud = 1) FROM transactions_clean
        UNION ALL SELECT 'sin_estado_comercio', COUNT(*) FILTER (WHERE merchant_state IS NULL) FROM transactions_clean
        UNION ALL SELECT 'sin_zip', COUNT(*) FILTER (WHERE zip IS NULL) FROM transactions_clean
        UNION ALL SELECT 'con_error', COUNT(*) FILTER (WHERE errors IS NOT NULL) FROM transactions_clean
        UNION ALL SELECT 'fecha_minima', CAST(MIN(txn_date) AS VARCHAR) FROM transactions_clean
        UNION ALL SELECT 'fecha_maxima', CAST(MAX(txn_date) AS VARCHAR) FROM transactions_clean
        UNION ALL SELECT 'clientes_activos', COUNT(DISTINCT client_id) FROM transactions_clean
        UNION ALL SELECT 'tarjetas_activas', COUNT(DISTINCT card_id) FROM transactions_clean
        UNION ALL SELECT 'comercios_unicos', COUNT(DISTINCT merchant_id) FROM transactions_clean
        """
    ).fetchdf()
    out = RESULTADOS_DIR / "calidad_datos.csv"
    df.to_csv(out, index=False, encoding="utf-8", lineterminator="\n")
    log.info("Reporte de calidad -> %s", out.relative_to(DATA_PROCESSED.parent.parent))


def main() -> None:
    t0 = time.time()
    _ensure_dirs()
    build_labels()
    dims = build_dimensions()

    con = duckdb.connect()
    con.execute(f"PRAGMA threads={DUCKDB_THREADS}")
    try:
        con.register("dim_mcc_df", dims["mcc"])
        build_clean_transactions(con)
        build_marts(con)
        export_powerbi_model(con)
        build_quality_report(con)
    finally:
        con.close()
    log.info("ETL completado en %.1fs", time.time() - t0)


if __name__ == "__main__":
    main()
