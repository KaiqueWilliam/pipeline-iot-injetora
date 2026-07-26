# Pipeline IoT Injetora

Pipeline ETL em Python para automatizar o processamento de arquivos CSV exportados de uma maquina injetora de plastico por pendrive.

O projeto segue a mesma ideia estrutural do `weather-data-pipeline`: scripts de ETL separados em `src/`, uma DAG em `dags/`, configuracao em `config/`, dados em `data/` e orquestracao opcional com Apache Airflow via Docker.

Ele le os arquivos brutos, remove linhas de evento como `START` e `AUTOSTART`, limpa bytes nulos, padroniza os nomes das colunas, converte metricas para numero, gera arquivos processados e carrega os dados em um banco SQL.

## Arquitetura

```text
data/raw/*.csv
    -> src/extract_injetora_data.py
    -> src/transform_data.py
    -> src/load_data.py
    -> PostgreSQL ou SQLite
```

## Estrutura

```text
.
├── dags/
│   └── injetora_dag.py          # DAG do Airflow
├── src/
│   ├── extract_injetora_data.py # Extracao dos CSVs
│   ├── transform_data.py        # Limpeza e padronizacao com Pandas
│   └── load_data.py             # Carga no banco e arquivos processados
├── config/
│   └── .env.example             # Variaveis de ambiente
├── data/raw/               # Entrada local dos CSVs brutos
├── data/processed/         # Saida CSV tratada
├── data/reports/           # Relatorios de qualidade
├── data/warehouse/         # Banco SQLite local
├── notebooks/              # Analises exploratorias
├── tests/                  # Testes automatizados
├── docker-compose.yaml     # Airflow, Postgres e Redis
├── main.py                 # Execucao local da pipeline
├── .python-version         # Versao Python usada no projeto
├── uv.lock                 # Lockfile de dependencias
├── requirements.txt
└── pyproject.toml
```

Os dados da fabrica e arquivos `.csv` ficam ignorados pelo Git para evitar publicar informacoes sensiveis no GitHub.

## Como Rodar

Com `uv`, seguindo o mesmo estilo do projeto `weather_pipe`:

```bash
uv sync
uv run python main.py
```

Ou crie e ative o ambiente virtual manualmente:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Copie os arquivos exportados da injetora para `data/raw/` ou deixe os CSVs na raiz do projeto.

Execute a pipeline:

```bash
python main.py
```

Para informar arquivos especificos:

```bash
python main.py --input "data/raw/*.csv"
```

## Configuracao

Para rodar local com SQLite, use `.env.example` como base:

```bash
cp .env.example .env
```

Variaveis disponiveis:

```env
DATABASE_URL=sqlite:///data/warehouse/injetora.sqlite
TABLE_NAME=injection_cycles
PROCESSED_DIR=data/processed
REPORTS_DIR=data/reports
```

Para rodar com Airflow e Postgres, use `config/.env.example`:

```bash
cp config/.env.example config/.env
docker compose up -d
```

Formato esperado em `config/.env`:

```env
user=airflow
password=airflow
database=injetora
host=postgres
port=5432
TABLE_NAME=injection_cycles
AIRFLOW_UID=50000
```

Depois acesse `http://localhost:8081`, login `airflow`, senha `airflow`, e ative a DAG `injetora_pipeline`.

## Validacao

Rode os testes:

```bash
python -m unittest discover -s tests -p "test_*.py"
```

Depois de executar a ETL, confira:

```text
data/processed/injetora_ciclos.csv
data/reports/quality_summary.json
data/warehouse/injetora.sqlite
```

## Publicar no GitHub

Antes de subir:

```bash
git status
git add README.md pyproject.toml uv.lock requirements.txt .python-version .env.example .gitignore main.py docker-compose.yaml src dags config tests data notebooks
git commit -m "Add ETL pipeline for injection machine CSV data"
git push origin main
```

Se o ambiente virtual antigo `projeto-injetora/` ainda aparecer como rastreado, remova apenas do Git, sem apagar da maquina:

```bash
git rm -r --cached projeto-injetora
git commit -m "Remove local virtual environment from repository"
```
