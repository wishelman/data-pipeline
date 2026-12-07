import os
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator

PROJECT_DIR = "/opt/airflow"
DBT_DIR = f"{PROJECT_DIR}/dbt_ecommerce"
DBT_BIN = f"{PROJECT_DIR}/dbt_venv/bin/dbt"

COMMON_ENV = {
    "POSTGRES_HOST": os.getenv("POSTGRES_HOST", "postgres"),
    "POSTGRES_PORT": os.getenv("POSTGRES_PORT", "5432"),
    "POSTGRES_USER": os.getenv("POSTGRES_USER", "warehouse"),
    "POSTGRES_PASSWORD": os.getenv("POSTGRES_PASSWORD", "warehouse"),
    "POSTGRES_DB": os.getenv("POSTGRES_DB", "warehouse"),
}

DBT_ENV = {
    **COMMON_ENV,
    "DBT_PROFILES_DIR": DBT_DIR,
}

DBT_COMMON_ARGS = (
    f"--profiles-dir {DBT_DIR} "
    f"--project-dir {DBT_DIR} "
    "--target-path /tmp/dbt_target "
    "--log-path /tmp/dbt_logs"
)

default_args = {
    "owner": "data-engineering",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
    "email_on_failure": False,
}

with DAG(
    dag_id="ecommerce_elt_pipeline",
    description="EL CSV ke PostgreSQL lalu transformasi dan pengujian data dengan dbt.",
    default_args=default_args,
    start_date=datetime(2025, 1, 1),
    schedule="@daily",
    catchup=False,
    max_active_runs=1,
    tags=["ecommerce", "dbt", "elt", "skripsi"],
) as dag:
    load_raw_data = BashOperator(
        task_id="load_raw_data",
        bash_command=f"python {PROJECT_DIR}/scripts/load_raw_to_postgres.py",
        env=COMMON_ENV,
        append_env=True,
    )

    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=f"cd {DBT_DIR} && {DBT_BIN} run {DBT_COMMON_ARGS}",
        env=DBT_ENV,
        append_env=True,
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=f"cd {DBT_DIR} && {DBT_BIN} test {DBT_COMMON_ARGS}",
        env=DBT_ENV,
        append_env=True,
    )

    load_raw_data >> dbt_run >> dbt_test
