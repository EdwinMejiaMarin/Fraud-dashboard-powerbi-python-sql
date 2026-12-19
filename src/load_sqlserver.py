"""Carga el data warehouse en SQL Server usando sqlcmd y scripts versionados.

Uso:
    python -m src.load_sqlserver

Requiere:
    - SQL Server local (por defecto .\\SQLEXPRESS) con autenticación de Windows.
    - sqlcmd en el PATH o en la ruta estándar de SQL Server Client SDK.
    - Variables opcionales en .env: SQLSERVER_SERVER, SQLSERVER_DATABASE.
"""
from __future__ import annotations

import argparse
import logging
import shutil
import subprocess
import time
from pathlib import Path

from src.config import (
    BASE_DIR,
    DIM_CARDS_CSV,
    DIM_CHANNEL_CSV,
    DIM_DATE_CSV,
    DIM_MCC_CSV,
    DIM_USERS_CSV,
    SQL_REPORTS_DIR,
    SQLSERVER_DATABASE,
    SQLSERVER_SERVER,
    TRANSACTIONS_SQL_CSV,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("sqlserver")

SQL_DIR = BASE_DIR / "sql" / "sqlserver"
DEFAULT_SQLCMD = Path(r"C:\Program Files\Microsoft SQL Server\Client SDK\ODBC\180\Tools\Binn\SQLCMD.EXE")


def _sqlcmd_path() -> str:
    found = shutil.which("sqlcmd")
    if found:
        return found
    if DEFAULT_SQLCMD.exists():
        return str(DEFAULT_SQLCMD)
    raise FileNotFoundError(
        "No se encontró sqlcmd. Instala SQL Server Command Line Utilities o agrégalo al PATH."
    )


def _run_sqlcmd(
    sqlcmd: str,
    script: Path,
    *,
    database: str | None = None,
    vars: dict[str, str] | None = None,
    output_file: Path | None = None,
) -> str:
    def quote(value: str) -> str:
        return f'"{value}"'

    # sqlcmd requiere comillas internas cuando el valor de -v contiene espacios
    # (p. ej. una ruta con "Data Analysis"); por eso se construye la línea de comando.
    cmd = (
        f"{quote(sqlcmd)} -S {quote(SQLSERVER_SERVER)} -E -C -b -I -f 65001"
        f" -i {quote(str(script))}"
    )
    if database:
        cmd += f" -d {quote(database)}"
    for key, value in (vars or {}).items():
        cmd += f" -v {key}={quote(value)}"
    t0 = time.time()
    log.info("Ejecutando %s ...", script.name)
    res = subprocess.run(cmd, shell=True, capture_output=True, cwd=str(BASE_DIR), timeout=3600)
    out = res.stdout.decode("utf-8", errors="replace")
    err = res.stderr.decode("utf-8", errors="replace")
    if res.returncode != 0:
        log.error("Salida:\n%s\nErrores:\n%s", out[-4000:], err[-4000:])
        raise RuntimeError(f"sqlcmd falló al ejecutar {script.name} (código {res.returncode})")
    if output_file is not None:
        output_file.parent.mkdir(parents=True, exist_ok=True)
        output_file.write_text(out + ("\n" + err if err.strip() else ""), encoding="utf-8")
    log.info("  %s completado en %.1fs", script.name, time.time() - t0)
    return out


def main() -> None:
    sqlcmd = _sqlcmd_path()
    for f in (DIM_USERS_CSV, DIM_CARDS_CSV, DIM_MCC_CSV, DIM_CHANNEL_CSV, DIM_DATE_CSV, TRANSACTIONS_SQL_CSV):
        if not f.exists():
            raise FileNotFoundError(f"Falta {f}. Ejecuta primero: python -m src.etl")

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--solo-indices", action="store_true",
                        help="Omite esquema y carga masiva; ejecuta índices y consultas.")
    args = parser.parse_args()

    log.info("Servidor SQL Server: %s | Base de datos: %s", SQLSERVER_SERVER, SQLSERVER_DATABASE)
    if not args.solo_indices:
        _run_sqlcmd(sqlcmd, SQL_DIR / "01_schema.sql")
        _run_sqlcmd(
            sqlcmd,
            SQL_DIR / "02_load_bulk.sql",
            vars={
                "DimDir": str(DIM_USERS_CSV.parent),
                "FactDir": str(TRANSACTIONS_SQL_CSV.parent),
            },
        )
    _run_sqlcmd(sqlcmd, SQL_DIR / "03_indexes_constraints.sql")
    log.info("Generando salida de consultas analíticas...")
    _run_sqlcmd(
        sqlcmd,
        SQL_DIR / "04_consultas_analiticas.sql",
        database=SQLSERVER_DATABASE,
        output_file=SQL_REPORTS_DIR / "consultas_sqlserver.txt",
    )
    log.info("Carga y validación de SQL Server completadas.")


if __name__ == "__main__":
    main()
