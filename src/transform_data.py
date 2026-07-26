from __future__ import annotations

import logging
from datetime import datetime, timezone

import pandas as pd


logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")


def normalize_numeric_columns(df: pd.DataFrame) -> pd.DataFrame:
    transformed = df.copy()

    for column in transformed.columns:
        if column == "source_file":
            continue

        series = transformed[column].astype(str).str.strip().str.replace(",", ".", regex=False)
        transformed[column] = pd.to_numeric(series, errors="coerce")

    return transformed


def rename_cycle_columns(df: pd.DataFrame) -> pd.DataFrame:
    renamed = df.copy()

    if "ciclo_t" in renamed.columns:
        renamed = renamed.rename(columns={"ciclo_t": "cycle_number"})

    for duplicated_cycle_column in ("ciclo_t_1", "ciclo_t_2"):
        if duplicated_cycle_column in renamed.columns:
            renamed = renamed.rename(columns={duplicated_cycle_column: "cycle_number_machine"})
            break

    return renamed


def data_transformations(df: pd.DataFrame) -> pd.DataFrame:
    logging.info("Iniciando transformacoes da injetora.")

    if df.empty:
        logging.warning("DataFrame vazio recebido na transformacao.")
        return df

    transformed = normalize_numeric_columns(df)
    transformed = rename_cycle_columns(transformed)
    transformed["ingested_at"] = datetime.now(timezone.utc).isoformat()

    transformed = transformed.drop_duplicates(subset=["source_file", "cycle_number"], keep="last")
    transformed = transformed.sort_values(["source_file", "cycle_number"]).reset_index(drop=True)

    logging.info("Transformacoes concluidas: %s linhas.", len(transformed))
    return transformed
