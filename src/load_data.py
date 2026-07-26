from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from urllib.parse import quote_plus

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text


logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_ENV_PATH = PROJECT_ROOT / "config" / ".env"
load_dotenv(CONFIG_ENV_PATH)
load_dotenv(PROJECT_ROOT / ".env")

DEFAULT_DATABASE_URL = "sqlite:///data/warehouse/injetora.sqlite"
DEFAULT_TABLE = "injection_cycles"
DEFAULT_PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
DEFAULT_REPORTS_DIR = PROJECT_ROOT / "data" / "reports"


def get_database_url() -> str:
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        return database_url

    user = os.getenv("user") or os.getenv("POSTGRES_USER")
    password = os.getenv("password") or os.getenv("POSTGRES_PASSWORD")
    database = os.getenv("database") or os.getenv("POSTGRES_DB")
    host = os.getenv("host") or os.getenv("POSTGRES_HOST") or "postgres"
    port = os.getenv("port") or os.getenv("POSTGRES_PORT") or "5432"

    if user and password and database:
        return f"postgresql+psycopg2://{user}:{quote_plus(password)}@{host}:{port}/{database}"

    return DEFAULT_DATABASE_URL


def get_table_name() -> str:
    return os.getenv("TABLE_NAME", DEFAULT_TABLE)


def get_engine(database_url: str | None = None):
    database_url = database_url or get_database_url()

    if database_url.startswith("sqlite:///"):
        db_path = Path(database_url.replace("sqlite:///", "", 1))
        if not db_path.is_absolute():
            db_path = PROJECT_ROOT / db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)

    logging.info("Conectando ao banco: %s", database_url)
    return create_engine(database_url)


def build_quality_report(df: pd.DataFrame) -> dict[str, object]:
    if df.empty:
        return {
            "rows": 0,
            "source_files": [],
            "numeric_columns": [],
            "nulls_by_column": {},
        }

    numeric_columns = [
        column
        for column in df.select_dtypes(include="number").columns
        if column not in {"cycle_number", "cycle_number_machine"}
    ]

    report: dict[str, object] = {
        "rows": int(len(df)),
        "source_files": sorted(df["source_file"].dropna().unique().tolist()),
        "numeric_columns": numeric_columns,
        "nulls_by_column": {column: int(value) for column, value in df.isna().sum().items()},
    }

    if numeric_columns:
        report["statistics"] = (
            df[numeric_columns]
            .describe()
            .transpose()
            .round(3)
            .reset_index(names="metric")
            .to_dict(orient="records")
        )

    return report


def save_processed_files(
    df: pd.DataFrame,
    processed_dir: Path = DEFAULT_PROCESSED_DIR,
    reports_dir: Path = DEFAULT_REPORTS_DIR,
) -> None:
    processed_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    processed_path = processed_dir / "injetora_ciclos.csv"
    report_json_path = reports_dir / "quality_summary.json"
    report_csv_path = reports_dir / "quality_statistics.csv"

    df.to_csv(processed_path, index=False)

    report = build_quality_report(df)
    report_json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    statistics = report.get("statistics", [])
    pd.DataFrame(statistics).to_csv(report_csv_path, index=False)

    logging.info("Arquivos processados salvos em %s e %s.", processed_dir, reports_dir)


def load_injetora_data(
    table_name: str,
    df: pd.DataFrame,
    database_url: str | None = None,
    if_exists: str = "replace",
) -> None:
    engine = get_engine(database_url)

    with engine.begin() as connection:
        df.to_sql(table_name, connection, if_exists=if_exists, index=False)
        connection.execute(text(f"CREATE INDEX IF NOT EXISTS idx_{table_name}_cycle ON {table_name} (cycle_number)"))

    logging.info("Dados carregados na tabela %s: %s linhas.", table_name, len(df))
