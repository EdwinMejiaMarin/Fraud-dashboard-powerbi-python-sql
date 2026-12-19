"""Carga el data warehouse en MySQL usando PyMySQL y los scripts de sql/mysql/.

Uso:
    python -m src.load_mysql

Variables de entorno (.env):
    MYSQL_HOST (localhost), MYSQL_PORT (3306), MYSQL_USER (root),
    MYSQL_PASSWORD, MYSQL_DATABASE (fraud_analytics)

Nota: la base de datos y las tablas se recrean (DROP/CREATE) en cada ejecución.
"""
from __future__ import annotations

import logging
import os
import time
from pathlib import Path

import pymysql
from pymysql.constants import CLIENT

from src.config import (
    BASE_DIR,
    DIM_USERS_CSV,
    MYSQL_DATABASE,
    MYSQL_HOST,
    MYSQL_PASSWORD,
    MYSQL_PORT,
    MYSQL_USER,
    TRANSACTIONS_SQL_CSV,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("mysql")

SQL_DIR = BASE_DIR / "sql" / "mysql"


def _connect(with_db: bool = False) -> pymysql.connections.Connection:
    return pymysql.connect(
        host=MYSQL_HOST,
        port=MYSQL_PORT,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=MYSQL_DATABASE if with_db else None,
        charset="utf8mb4",
        local_infile=True,
        client_flag=CLIENT.LOCAL_FILES,
        autocommit=True,
    )


def _run_script(conn: pymysql.connections.Connection, script: Path, replacements: dict[str, str] | None = None) -> None:
    sql = script.read_text(encoding="utf-8")
    for key, value in (replacements or {}).items():
        sql = sql.replace(key, value)
    statements = [s.strip() for s in sql.split(";") if s.strip() and not s.strip().startswith("--")]
    t0 = time.time()
    log.info("Ejecutando %s (%s sentencias)...", script.name, len(statements))
    with conn.cursor() as cur:
        for stmt in statements:
            # Ignorar comentarios sueltos al inicio de una sentencia
            lines = [ln for ln in stmt.splitlines() if not ln.strip().startswith("--")]
            clean = "\n".join(lines).strip()
            if clean:
                cur.execute(clean)
    log.info("  %s completado en %.1fs", script.name, time.time() - t0)


def main() -> None:
    for f in (DIM_USERS_CSV, TRANSACTIONS_SQL_CSV):
        if not f.exists():
            raise FileNotFoundError(f"Falta {f}. Ejecuta primero: python -m src.etl")
    if not os.getenv("MYSQL_PASSWORD"):
        log.warning(
            "MYSQL_PASSWORD está vacío. Configura tu contraseña en .env "
            "(ver .env.example) antes de ejecutar la carga."
        )

    log.info("Conectando a MySQL %s:%s como %s...", MYSQL_HOST, MYSQL_PORT, MYSQL_USER)
    conn = _connect(with_db=False)
    try:
        try:
            with conn.cursor() as cur:
                cur.execute("SET GLOBAL local_infile = 1")
        except pymysql.MySQLError as exc:
            log.warning("No se pudo activar local_infile globalmente: %s", exc)

        _run_script(conn, SQL_DIR / "01_schema.sql")
        conn.select_db(MYSQL_DATABASE)
        dims_dir = DIM_USERS_CSV.parent.as_posix()
        fact_dir = TRANSACTIONS_SQL_CSV.parent.as_posix()
        _run_script(
            conn,
            SQL_DIR / "02_load_data.sql",
            {"{{DIM_DIR}}": dims_dir, "{{FACT_DIR}}": fact_dir},
        )
        _run_script(conn, SQL_DIR / "03_indexes.sql")
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM fact_transactions")
            n = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM dim_users")
            nu = cur.fetchone()[0]
            cur.execute("SELECT SUM(is_fraud) FROM fact_transactions")
            nf = cur.fetchone()[0]
        log.info("MySQL cargado: %s transacciones, %s usuarios, %s fraudes.", f"{n:,}", f"{nu:,}", f"{int(nf):,}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
