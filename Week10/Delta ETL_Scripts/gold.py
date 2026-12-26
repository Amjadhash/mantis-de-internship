import os
from pathlib import Path

os.environ.pop("SPARK_HOME", None)

from pyspark.sql import SparkSession
from pyspark.sql.functions import count, current_timestamp
from delta import configure_spark_with_delta_pip

BASE_DIR = Path(__file__).resolve().parent

SILVER = BASE_DIR / "data" / "silver"
GOLD = BASE_DIR / "data" / "gold"

builder = (
    SparkSession.builder
    .master("local[*]")
    .appName("GoldLayer")
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
    .config(
        "spark.sql.catalog.spark_catalog",
        "org.apache.spark.sql.delta.catalog.DeltaCatalog",
    )
)

spark = configure_spark_with_delta_pip(builder).getOrCreate()
spark.sparkContext.setLogLevel("ERROR")

silver_customers = spark.read.format("delta").load(str(SILVER / "customers"))

gold_customer_summary = (
    silver_customers
    .groupBy("customer_name")
    .agg(count("*").alias("customer_count"))
    .withColumn("_gold_processed_at", current_timestamp())
)

gold_customer_summary.show(truncate=False)

(
    gold_customer_summary.write
    .format("delta")
    .mode("overwrite")
    .save(str(GOLD / "customer_summary"))
)

gold_check = spark.read.format("delta").load(str(GOLD / "customer_summary"))
gold_check.show(truncate=False)
spark.stop()