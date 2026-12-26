from pyspark.sql import functions as F
from common import get_spark

spark = get_spark("GoldCustomerOrders")

customers = spark.read.format("delta").load("data/silver/customers")
orders = spark.read.format("delta").load("data/silver/orders")
products = spark.read.format("delta").load("data/silver/products")

order_lines = (
    orders.alias("o")
    .join(products.alias("p"), "product_id", "inner")
    .select(
        "o.customer_id",
        "o.order_id",
        "o.quantity",
        "o.order_date",
        (F.col("o.quantity") * F.col("p.price")).alias("line_total"),
    )
)

gold = (
    customers.select("customer_id", "customer_name")
    .join(order_lines, "customer_id", "left")
    .groupBy("customer_id", "customer_name")
    .agg(
        F.countDistinct("order_id").alias("total_orders"),
        F.coalesce(F.sum("quantity"), F.lit(0)).alias("total_units"),
        F.coalesce(F.sum("line_total"), F.lit(0)).alias("total_spent"),
        F.max("order_date").alias("last_order_date"),
    )
    .withColumn("_gold_processed_at", F.current_timestamp())
    .orderBy(F.desc("total_spent"))
)

(
    gold.write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .save("data/gold/customer_orders")
)

spark.read.format("delta").load("data/gold/customer_orders").show(truncate=False)
spark.stop()