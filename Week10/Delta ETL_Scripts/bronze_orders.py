from pyspark.sql import functions as F
from common import get_spark

spark = get_spark("BronzeOrders")

df = (
    spark.read.json("data/raw/orders/*.json")
    .withColumn("_ingested_at", F.current_timestamp())
    .withColumn("_source_file", F.input_file_name())
)

df.write.format("delta").mode("overwrite").save("data/bronze/orders")

spark.read.format("delta").load("data/bronze/orders").show(truncate=False)
spark.stop()