# dags/shopease_pipeline.py
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from datetime import datetime, timedelta
import sys

sys.path.insert(0, "/opt/airflow/project")

from pipeline import (
    run_extract_and_load_dimensions,
    run_transform,
    run_quality,
    run_load_facts,
    verify_counts
)

default_args = {
    "owner": "data-eng",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}


def task_transform(**context):
    """Wrapper: calls pipeline.run_transform() and pushes result to XCom."""
    result = run_transform()
    ti = context["ti"]
    ti.xcom_push(key="fact_rows", value=result.get("fact_rows", []) if result else [])
    ti.xcom_push(key="new_watermark", value=result.get("new_watermark") if result else None)


def task_quality(**context):
    """Wrapper: pulls fact_rows from XCom, runs quality gate."""
    ti = context["ti"]
    fact_rows = ti.xcom_pull(task_ids="transform", key="fact_rows") or []
    run_quality(fact_rows)


def task_load(**context):
    """Wrapper: pulls fact_rows + watermark from XCom, runs load."""
    ti = context["ti"]
    fact_rows = ti.xcom_pull(task_ids="transform", key="fact_rows") or []
    new_wm    = ti.xcom_pull(task_ids="transform", key="new_watermark")
    run_load_facts(fact_rows, new_wm)


with DAG(
    dag_id="shopease_warehouse_pipeline",
    default_args=default_args,
    description="ShopEase ETL: modular phases",
    start_date=datetime(2026, 1, 1),
    schedule="@daily",
    catchup=False,
    tags=["shopease", "etl", "daily"],
    max_active_runs=1,
) as dag:

    extract_and_load_dims = PythonOperator(
        task_id="extract_and_load_dims",
        python_callable=run_extract_and_load_dimensions,
    )

    transform = PythonOperator(
        task_id="transform",
        python_callable=task_transform,
    )

    quality_gate = PythonOperator(
        task_id="quality_gate",
        python_callable=task_quality,
    )

    load_facts = PythonOperator(
        task_id="load_facts",
        python_callable=task_load,
    )

    verify_counts_task = PythonOperator(
    task_id="verify_counts",
    python_callable=verify_counts,
)

    extract_and_load_dims >> transform >> quality_gate >> load_facts >> verify_counts_task