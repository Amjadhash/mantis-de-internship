from pyspark.sql import functions as F
from common import get_spark

spark = get_spark("Silver")


def read_bronze(name):
    return spark.read.format("delta").load(f"data/bronze/{name}")


def write_silver(name, typed, is_valid, key):
    typed = typed.withColumn("_silver_processed_at", F.current_timestamp())
    valid = typed.filter(is_valid).dropDuplicates([key])
    rejected = (
        typed.filter(~F.coalesce(is_valid, F.lit(False)))
        .withColumn("_rejected_at", F.current_timestamp())
    )
    (
        valid.write.format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .save(f"data/silver/{name}")
    )
    (
        rejected.write.format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .save(f"data/quarantine/{name}")
    )
    print(f"Silver {name}: {valid.count()} valid, {rejected.count()} rejected")


customers = (
    read_bronze("customers")
    .withColumn("customer_id", F.col("id").cast("long"))
    .withColumn("customer_name", F.trim("name"))
    .drop("id", "name")
)
write_silver(
    "customers",
    customers,
    F.col("customer_id").isNotNull() & F.col("customer_name").isNotNull(),
    "customer_id",
)

products = (
    read_bronze("products")
    .withColumn("product_id", F.col("product_id").cast("long"))
    .withColumn("product_name", F.trim("product_name"))
    .withColumn("category", F.initcap(F.trim("category")))
    .withColumn("price", F.col("price").cast("decimal(10,2)"))
)
write_silver(
    "products",
    products,
    F.col("product_id").isNotNull()
    & F.col("product_name").isNotNull()
    & (F.col("price") >= 0),
    "product_id",
)

orders = (
    read_bronze("orders")
    .withColumn("order_id", F.col("order_id").cast("long"))
    .withColumn("customer_id", F.col("customer_id").cast("long"))
    .withColumn("product_id", F.col("product_id").cast("long"))
    .withColumn("quantity", F.col("quantity").cast("int"))
    .withColumn("order_date", F.to_date("order_date"))
)
write_silver(
    "orders",
    orders,
    F.col("order_id").isNotNull()
    & F.col("customer_id").isNotNull()
    & F.col("product_id").isNotNull()
    & (F.col("quantity") > 0)
    & F.col("order_date").isNotNull(),
    "order_id",
)

spark.stop()