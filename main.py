from __future__ import annotations

import argparse
import os
from pathlib import Path

from dotenv import load_dotenv

from src.extract_injetora_data import DEFAULT_INPUT_PATTERNS, extract_injetora_data_pipe
from src.load_data import (
    DEFAULT_DATABASE_URL,
    DEFAULT_PROCESSED_DIR,
    DEFAULT_REPORTS_DIR,
    DEFAULT_TABLE,
    load_injetora_data,
    save_processed_files,
)
from src.transform_data import data_transformations


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Pipeline ETL para CSVs de maquina injetora.")
    parser.add_argument(
        "--input",
        nargs="+",
        default=list(DEFAULT_INPUT_PATTERNS),
        help="Arquivos ou globs de CSV. Padrao: *.csv data/raw/*.csv",
    )
    parser.add_argument("--processed-dir", default=os.getenv("PROCESSED_DIR", str(DEFAULT_PROCESSED_DIR)))
    parser.add_argument("--reports-dir", default=os.getenv("REPORTS_DIR", str(DEFAULT_REPORTS_DIR)))
    parser.add_argument("--database-url", default=os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL))
    parser.add_argument("--table", default=os.getenv("TABLE_NAME", DEFAULT_TABLE))
    parser.add_argument("--if-exists", choices=["fail", "replace", "append"], default="replace")
    return parser.parse_args()


def run_pipeline(args: argparse.Namespace | None = None):
    load_dotenv("config/.env")
    load_dotenv()
    args = args or parse_args()

    raw_df = extract_injetora_data_pipe(args.input)
    transformed_df = data_transformations(raw_df)
    save_processed_files(transformed_df, Path(args.processed_dir), Path(args.reports_dir))
    load_injetora_data(args.table, transformed_df, args.database_url, args.if_exists)
    return transformed_df


def main() -> None:
    dataframe = run_pipeline()
    print(f"Pipeline concluida: {len(dataframe)} linhas carregadas.")


if __name__ == "__main__":
    main()
