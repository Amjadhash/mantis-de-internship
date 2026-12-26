"""Airflow DAG: schedules the local Delta medallion ETL (runs on Linux/WSL2/Docker)."""
import os
from datetime import datetime, timedelta

from airflow import DAG

try:                                            # Airflow 3
    from airflow.providers.standard.operators.bash import BashOperator
except ImportError:                             # Airflow 2
    from airflow.operators.bash import BashOperator

PROJECT_DIR = os.environ.get("PIPELINE_DIR", "/opt/pipeline")
PYTHON = os.environ.get("PIPELINE_PYTHON", "python")

default_args = {
    "owner": "data-eng",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="delta_medallion_etl",
    description="Bronze -> Silver -> Gold (+ SCD2 dim) -> OPTIMIZE/VACUUM",
    start_date=datetime(2026, 12, 1),
    schedule="0 2 * * *",           # daily at 02:00
    catchup=False,
    max_active_runs=1,
    default_args=default_args,
    tags=["delta", "medallion"],
) as dag:

    def run(script):
        return BashOperator(
            task_id=script.removesuffix(".py"),
            bash_command=f"cd {PROJECT_DIR} && {PYTHON} {script}",
        )

    bronze = run("bronze.py")
    silver = run("silver.py")
    dim_customer = run("scd2_dim_customer.py")
    gold_customer_orders = run("gold_customer_orders.py")
    gold_product_sales = run("gold_product_sales.py")
    maintenance = run("maintenance.py")

    bronze >> silver >> dim_customer
    silver >> [gold_customer_orders, gold_product_sales]
    [dim_customer, gold_customer_orders, gold_product_sales] >> maintenance
