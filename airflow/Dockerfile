FROM apache/airflow:2.9.3-python3.11

USER airflow

RUN python -m venv /opt/airflow/dbt_venv \
    && /opt/airflow/dbt_venv/bin/pip install --no-cache-dir --upgrade pip \
    && /opt/airflow/dbt_venv/bin/pip install --no-cache-dir "dbt-core==1.8.2" "dbt-postgres==1.8.2"
