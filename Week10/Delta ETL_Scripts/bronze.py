from pyspark.sql import functions as F
from common import get_spark

DATASETS = {
    "customers": "nifi",
    "orders": "file",
    "products": "file",
}

spark = get_spark("Bronze")

for name, source_system in DATASETS.items():
    df = (
        spark.read.json(f"data/raw/{name}/*.json")
        .withColumn("_ingested_at", F.current_timestamp())
        .withColumn("_ingest_date", F.current_date())
        .withColumn("_source_file", F.col("_metadata.file_path"))
        .withColumn("_source_system", F.lit(source_system))
    )
    df.write.format("delta") \
        .mode("overwrite") \
        .option("overwriteSchema", "true") \
        .save(f"data/bronze/{name}")
    print(f"Bronze {name}: {df.count()} rows")

spark.stop()

