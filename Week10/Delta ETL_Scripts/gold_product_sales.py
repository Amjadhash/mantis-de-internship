from pyspark.sql import functions as F
from common import get_spark

spark = get_spark("GoldProductSales")

orders = spark.read.format("delta").load("data/silver/orders")
products = spark.read.format("delta").load("data/silver/products")

gold = (
    orders.join(products, "product_id", "inner")
    .withColumn("line_total", F.col("quantity") * F.col("price"))
    .groupBy("product_id", "product_name", "category")
    .agg(
        F.sum("quantity").alias("units_sold"),
        F.sum("line_total").alias("revenue"),
        F.countDistinct("customer_id").alias("unique_customers"),
    )
    .withColumn("_gold_processed_at", F.current_timestamp())
    .orderBy(F.desc("revenue"))
)

gold.write.format("delta").mode("overwrite").save("data/gold/product_sales")

spark.read.format("delta").load("data/gold/product_sales").show(truncate=False)
spark.stop()