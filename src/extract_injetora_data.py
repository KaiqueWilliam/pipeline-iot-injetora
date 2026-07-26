from __future__ import annotations

import logging
import re
import unicodedata
from glob import glob
from io import StringIO
from pathlib import Path
from typing import Iterable

import pandas as pd


logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INPUT_PATTERNS = ("*.csv", "data/raw/*.csv")


def slugify(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii")
    ascii_value = ascii_value.lower()
    ascii_value = re.sub(r"\[(.*?)\]", r"_\1", ascii_value)
    ascii_value = re.sub(r"[^a-z0-9]+", "_", ascii_value)
    ascii_value = re.sub(r"_+", "_", ascii_value).strip("_")
    return ascii_value or "coluna"


def make_unique_columns(columns: Iterable[str]) -> list[str]:
    seen: dict[str, int] = {}
    unique_columns: list[str] = []

    for column in columns:
        base = slugify(str(column))
        seen[base] = seen.get(base, 0) + 1
        unique_columns.append(base if seen[base] == 1 else f"{base}_{seen[base]}")

    return unique_columns


def resolve_input_files(patterns: Iterable[str] = DEFAULT_INPUT_PATTERNS) -> list[Path]:
    files: list[Path] = []

    for pattern in patterns:
        path = Path(pattern)
        if path.is_file():
            candidates = [path]
        elif path.is_absolute():
            candidates = [Path(candidate) for candidate in glob(pattern)]
        else:
            candidates = PROJECT_ROOT.glob(pattern)

        for candidate in candidates:
            candidate = candidate.resolve()
            if candidate.is_file() and candidate.suffix.lower() == ".csv":
                files.append(candidate)

    return sorted(set(files))


def read_machine_csv(path: Path) -> pd.DataFrame:
    logging.info("Lendo CSV bruto: %s", path)

    content = path.read_bytes().replace(b"\x00", b"").decode("utf-8", errors="ignore")
    df = pd.read_csv(StringIO(content), sep=";", dtype=str, engine="python")
    df = df.dropna(axis=1, how="all")
    df.columns = make_unique_columns(df.columns)

    if df.empty:
        logging.warning("Arquivo sem dados validos: %s", path)
        return df

    first_column = df.columns[0]
    df[first_column] = df[first_column].astype(str).str.strip()
    df = df[df[first_column].str.fullmatch(r"\d+")]
    df = df.dropna(axis=1, how="all")
    df["source_file"] = path.name
    return df.reset_index(drop=True)


def extract_injetora_data_pipe(input_patterns: Iterable[str] = DEFAULT_INPUT_PATTERNS) -> pd.DataFrame:
    input_files = resolve_input_files(input_patterns)
    if not input_files:
        raise FileNotFoundError("Nenhum CSV encontrado. Coloque arquivos em data/raw/ ou informe --input.")

    frames = [read_machine_csv(path) for path in input_files]
    frames = [frame for frame in frames if not frame.empty]

    if not frames:
        raise ValueError("Os CSVs encontrados nao possuem linhas de ciclo validas.")

    df = pd.concat(frames, ignore_index=True, sort=False)
    logging.info("Extracao concluida: %s linhas de %s arquivo(s).", len(df), len(input_files))
    return df
