from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
import sys

import pandas as pd
from airflow.decorators import dag, task
from dotenv import load_dotenv


sys.path.insert(0, "/opt/airflow")
sys.path.insert(0, "/opt/airflow/src")

from extract_injetora_data import extract_injetora_data_pipe
from load_data import get_table_name, load_injetora_data, save_processed_files
from transform_data import data_transformations


env_path = Path("/opt/airflow/config/.env")
load_dotenv(env_path)

RAW_PATH = "/opt/airflow/data/raw/*.csv"
TEMP_PATH = "/opt/airflow/data/processed/temp_injetora_ciclos.csv"


@dag(
    dag_id="injetora_pipeline",
    default_args={
        "owner": "airflow",
        "depends_on_past": False,
        "retries": 2,
        "retry_delay": timedelta(minutes=5),
    },
    description="Pipeline ETL - Maquina injetora de plastico",
    schedule="@daily",
    start_date=datetime(2026, 7, 1),
    catchup=False,
    tags=["injetora", "etl", "iot"],
)
def injetora_pipeline():
    @task
    def extract():
        df = extract_injetora_data_pipe([RAW_PATH])
        Path(TEMP_PATH).parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(TEMP_PATH, index=False)

    @task
    def transform():
        df = pd.read_csv(TEMP_PATH)
        transformed_df = data_transformations(df)
        transformed_df.to_csv(TEMP_PATH, index=False)
        save_processed_files(transformed_df)

    @task
    def load():
        df = pd.read_csv(TEMP_PATH)
        load_injetora_data(get_table_name(), df, if_exists="append")

    extract() >> transform() >> load()


injetora_pipeline()
