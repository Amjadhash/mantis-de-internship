from pyspark.sql import functions as F
from common import get_spark

spark = get_spark("SilverOrders")

bronze = spark.read.format("delta").load("data/bronze/orders")

typed = (
    bronze
    .withColumn("order_id", F.col("order_id").cast("long"))
    .withColumn("customer_id", F.col("customer_id").cast("long"))
    .withColumn("amount", F.col("amount").cast("decimal(10,2)"))
    .withColumn("order_date", F.to_date("order_date"))
)

is_valid = (
    F.col("order_id").isNotNull()
    & F.col("customer_id").isNotNull()
    & (F.col("amount") > 0)
    & F.col("order_date").isNotNull()
)

valid = typed.filter(is_valid).dropDuplicates(["order_id"])
rejected = (
    typed.filter(~F.coalesce(is_valid, F.lit(False)))
    .withColumn("_rejected_at", F.current_timestamp())
)

valid.write.format("delta").mode("overwrite").save("data/silver/orders")
rejected.write.format("delta").mode("append").save("data/quarantine/orders")

spark.read.format("delta").load("data/silver/orders").show(truncate=False)
spark.stop()