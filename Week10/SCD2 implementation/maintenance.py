from delta.tables import DeltaTable
from common import get_spark

RETENTION_HOURS = 168   # 7 days (Delta default); shorter limits time travel

TABLES = {
    "data/gold/dim_customer": ["customer_id"],             # dimension
    "data/silver/orders": ["customer_id", "product_id"],   # fact-like table
    "data/gold/customer_orders": [],
    "data/gold/product_sales": [],
}

spark = get_spark("DeltaMaintenance")


def stats(path):
    row = DeltaTable.forPath(spark, path).detail().select("numFiles", "sizeInBytes").first()
    return row["numFiles"], row["sizeInBytes"]


for path, zcols in TABLES.items():
    if not DeltaTable.isDeltaTable(spark, path):
        print(f"skip (not a Delta table): {path}")
        continue
    dt = DeltaTable.forPath(spark, path)
    before = stats(path)

    if zcols:
        dt.optimize().executeZOrderBy(*zcols)   # compaction + Z-ORDER
    else:
        dt.optimize().executeCompaction()       # compaction only

    dt.vacuum(RETENTION_HOURS)                  # remove files older than retention

    after = stats(path)
    print(f"{path}: files {before[0]} -> {after[0]}, bytes {before[1]} -> {after[1]}")
    (
        dt.history(3)
        .select("version", "timestamp", "operation", "operationMetrics")
        .show(truncate=60)
    )

spark.stop()
