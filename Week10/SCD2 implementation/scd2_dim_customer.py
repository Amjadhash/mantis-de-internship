import operator
from datetime import datetime
from functools import reduce

from delta.tables import DeltaTable
from pyspark.sql import functions as F
from common import get_spark

SOURCE = "data/silver/customers"
TARGET = "data/gold/dim_customer"
TRACKED = ["customer_name"]          # attributes whose change creates a new version

spark = get_spark("DimCustomerSCD2")
load_ts = datetime.now()

src = (
    spark.read.format("delta").load(SOURCE)
    .select("customer_id", *TRACKED)
    .dropDuplicates(["customer_id"])
    .withColumn("effective_from", F.lit(load_ts).cast("timestamp"))
)


def surrogate_key(id_col, ts_col):
    return F.sha2(
        F.concat_ws("|", F.col(id_col).cast("string"), F.col(ts_col).cast("string")), 256
    )


if not DeltaTable.isDeltaTable(spark, TARGET):
    (
        src.withColumn("customer_sk", surrogate_key("customer_id", "effective_from"))
        .withColumn("effective_to", F.lit(None).cast("timestamp"))
        .withColumn("is_current", F.lit(True))
        .select("customer_sk", "customer_id", *TRACKED,
                "effective_from", "effective_to", "is_current")
        .write.format("delta").save(TARGET)
    )
    print("dim_customer created (initial load)")
else:
    dim = DeltaTable.forPath(spark, TARGET)

    current = (
        dim.toDF().filter("is_current = true")
        .select("customer_id", *[F.col(c).alias(f"cur_{c}") for c in TRACKED])
    )
    changed_expr = reduce(
        operator.or_, [~F.col(c).eqNullSafe(F.col(f"cur_{c}")) for c in TRACKED]
    )
    # Existing customers whose tracked attributes changed -> need a NEW version row
    changed = src.join(current, "customer_id").filter(changed_expr).select(*src.columns)

    # mergeKey = NULL  -> never matches -> forces an INSERT of the new version
    # mergeKey = id    -> matches current row -> lets us CLOSE the old version
    staged = (
        changed.withColumn("mergeKey", F.lit(None).cast("long"))
        .unionByName(src.withColumn("mergeKey", F.col("customer_id").cast("long")))
    )

    change_cond = " OR ".join(f"NOT (t.{c} <=> s.{c})" for c in TRACKED)
    insert_values = {
        "customer_sk": surrogate_key("s.customer_id", "s.effective_from"),
        "customer_id": "s.customer_id",
        "effective_from": "s.effective_from",
        "effective_to": F.lit(None).cast("timestamp"),
        "is_current": F.lit(True),
    }
    insert_values.update({c: f"s.{c}" for c in TRACKED})

    (
        dim.alias("t")
        .merge(staged.alias("s"), "t.customer_id = s.mergeKey AND t.is_current = true")
        .whenMatchedUpdate(
            condition=change_cond,
            set={"is_current": F.lit(False), "effective_to": F.col("s.effective_from")},
        )
        .whenNotMatchedInsert(values=insert_values)
        .execute()

    )
    print("dim_customer merged")

(
    spark.read.format("delta").load(TARGET)
    .orderBy("customer_id", "effective_from")
    .show(truncate=False)
)
spark.stop()
