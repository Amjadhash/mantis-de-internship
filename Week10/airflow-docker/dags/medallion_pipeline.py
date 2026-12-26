from datetime import datetime, timedelta
from airflow.sdk import DAG
from airflow.providers.standard.operators.bash import BashOperator

PROJECT = "/mnt/c/Users/Eithar/PycharmProjects/Week10"
PYTHON = "/home/eithar/af-venv/bin/python"


def run(task_id, script):
    return BashOperator(
        task_id=task_id,
        bash_command=f"cd {PROJECT} && {PYTHON} {script}",
        retries=1,
        retry_delay=timedelta(minutes=1),
    )


with DAG(
    "medallion_pipeline",
    start_date=datetime(2026, 12, 1),
    schedule="@hourly",
    catchup=False,
    max_active_runs=1,
    max_active_tasks=1,
) as DAG:
    bronze = run("bronze", "bronze.py")
    silver = run("silver", "silver.py")
    dim = run("scd2_dim_customer", "scd2_dim_customer.py")
    gold_p = run("gold_product_sales", "gold_product_sales.py")
    gold_c = run("gold_customer_orders", "gold_customer_orders.py")
    maint = run("maintenance", "maintenance.py")

    bronze >> silver >> [dim, gold_p, gold_c] >> maint