# PySpark Troubleshooting Runbook

## 1. Purpose

This runbook describes common PySpark errors and troubleshooting techniques in Databricks.

PySpark is the Python API for Apache Spark. It allows developers to process large datasets using distributed computing.

PipelineGuard uses this knowledge to help users understand PySpark application failures, DataFrame errors, transformation issues, join problems, and execution performance.

## 2. PySpark Execution Overview

A typical PySpark application follows this execution flow:

```text
PySpark Application
        |
        v
Spark Driver
        |
        v
Logical Plan
        |
        v
Optimized Logical Plan
        |
        v
Physical Plan
        |
        v
Spark Executors
        |
        v
Tasks
        |
        v
Output Data
```

Important concepts:

| Component | Responsibility |
|---|---|
| SparkSession | Entry point for working with Spark |
| DataFrame | Distributed collection of structured data |
| Transformation | Defines a new DataFrame from an existing DataFrame |
| Action | Triggers execution of a Spark computation |
| Catalyst Optimizer | Optimizes logical query plans |
| Physical Plan | Describes how Spark executes a query |
| Driver | Coordinates application execution |
| Executor | Executes tasks and processes data |
| Partition | Divides distributed data into manageable pieces |
| Shuffle | Redistributes data across partitions |

Transformations such as `select`, `filter`, and `join` are generally lazy. Spark executes the computation when an action such as `count`, `collect`, or `write` is invoked.

## 3. Common PySpark Errors

### 3.1 COLUMN_NOT_FOUND

**Description**

A PySpark operation references a column that does not exist in the DataFrame.

Example:

```python
df.select("customer_id", "customer_name")
```

If `customer_name` does not exist, Spark raises an unresolved column error.

**Common causes**

- Incorrect column name.
- Column renamed in an upstream transformation.
- Incorrect table schema.
- Case-sensitivity differences.
- Incorrect alias reference.

**Troubleshooting**

1. Inspect the DataFrame schema.
2. Verify the column name.
3. Check upstream transformations.
4. Review aliases used in joins.
5. Confirm the source table schema.

Useful commands:

```python
df.printSchema()
df.columns
df.show(5)
```

### 3.2 DATA_TYPE_MISMATCH

**Description**

An operation attempts to use incompatible data types.

Example:

```python
df.filter("amount > '100'")
```

If `amount` is numeric, comparing it with a string can cause a type mismatch or implicit conversion issue depending on the expression and Spark configuration.

**Common causes**

- String compared with an integer.
- Invalid date conversion.
- Incompatible join-key types.
- Incorrect schema definition.
- Unexpected source data types.

**Troubleshooting**

1. Inspect the DataFrame schema.
2. Identify the columns involved in the operation.
3. Check the expected data types.
4. Apply explicit casting where appropriate.
5. Validate the converted values.

Example:

```python
from pyspark.sql.functions import col

df = df.withColumn(
    "amount",
    col("amount").cast("double")
)
```

Check whether casting creates null values before using the converted column.

### 3.3 ANALYSIS_EXCEPTION

**Description**

Spark cannot analyze a query or DataFrame operation because the expression, column reference, or operation is invalid.

**Common causes**

- Unresolved columns.
- Ambiguous column names.
- Invalid expressions.
- Incorrect aggregation.
- Invalid aliases.
- Incompatible data types.

**Troubleshooting**

1. Read the complete exception message.
2. Identify the failing DataFrame operation.
3. Inspect the schema.
4. Check column references and aliases.
5. Verify aggregation expressions.
6. Review the logical plan if needed.

Useful command:

```python
df.explain(True)
```

This displays the query plans and helps identify how Spark interprets the DataFrame operations.

### 3.4 AMBIGUOUS_COLUMN_REFERENCE

**Description**

A column reference is ambiguous because multiple input DataFrames contain columns with the same name.

Example:

```python
joined_df = customers.join(
    orders,
    customers.customer_id == orders.customer_id
)
```

Both DataFrames contain `customer_id`.

**Common causes**

- Joining DataFrames with overlapping column names.
- Referencing a column without qualifying its source.
- Missing aliases.
- Selecting duplicate column names.

**Troubleshooting**

Use DataFrame aliases and qualified column references.

```python
from pyspark.sql.functions import col

customers = customers.alias("c")
orders = orders.alias("o")

joined_df = customers.join(
    orders,
    col("c.customer_id") == col("o.customer_id"),
    "inner"
).select(
    col("c.customer_id"),
    col("c.customer_name"),
    col("o.order_id")
)
```

Select the required columns explicitly after joins.

### 3.5 CAST_INVALID_INPUT

**Description**

Spark cannot convert a source value into the requested data type.

Example:

```python
df.withColumn(
    "amount",
    col("amount").cast("int")
)
```

The source may contain values such as `"ABC"` that cannot be converted to an integer.

**Common causes**

- Invalid numeric strings.
- Incorrect date formats.
- Unexpected source values.
- Mixed data types in a column.
- Incorrect conversion assumptions.

**Troubleshooting**

1. Identify the failing column.
2. Inspect source values.
3. Determine the expected data type.
4. Identify invalid records.
5. Apply an appropriate validation or conversion strategy.
6. Monitor records that fail conversion.

Example:

```python
from pyspark.sql.functions import col, expr

df = df.withColumn(
    "amount",
    expr("try_cast(amount AS INT)")
)
```

`try_cast` can return null for invalid values where supported by the Databricks SQL and Spark environment.

Do not silently discard invalid records without an appropriate data-quality policy.

### 3.6 NULL_VALUE_ISSUE

**Description**

Unexpected null values affect DataFrame transformations, filters, joins, or aggregations.

**Common causes**

- Missing source values.
- Left or right joins with unmatched records.
- Failed type conversions.
- Incorrect data mapping.
- Optional source fields.

**Troubleshooting**

Check null counts:

```python
from pyspark.sql.functions import col, count, when

df.select(
    count(
        when(col("customer_id").isNull(), 1)
    ).alias("null_customer_id")
).show()
```

Check whether nulls are expected or indicate a data-quality issue.

Use appropriate handling:

```python
df = df.fillna({
    "status": "UNKNOWN"
})
```

Do not replace nulls blindly. Choose a default only when it is valid for the business meaning of the column.

### 3.7 JOIN_DATA_MULTIPLICATION

**Description**

A join produces more rows than expected because one or both join keys contain duplicate values.

Example:

```python
result = customers.join(
    orders,
    "customer_id",
    "inner"
)
```

If the customer table contains multiple records for the same customer ID, the join may multiply matching order records.

**Common causes**

- Duplicate join keys.
- Incorrect join condition.
- Unexpected many-to-many relationships.
- Missing filtering conditions.
- Incorrect source grain.

**Troubleshooting**

1. Identify the intended grain of both DataFrames.
2. Check uniqueness of join keys.
3. Compare row counts before and after the join.
4. Review the join condition.
5. Identify duplicate records.
6. Apply deduplication only when business rules support it.

Example:

```python
from pyspark.sql.functions import count

customers.groupBy("customer_id") \
    .agg(count("*").alias("record_count")) \
    .filter("record_count > 1") \
    .show()
```

### 3.8 DATA_SKEW

**Description**

Data skew occurs when data is unevenly distributed across Spark partitions.

Some tasks process significantly more records than others.

Example:

- 199 Spark tasks complete in approximately 30 seconds.
- One remaining task runs for approximately 30 minutes.

This may indicate a skewed partition or another task-specific bottleneck.

**Common causes**

- Highly frequent join keys.
- Uneven partition distribution.
- Large numbers of records associated with a small number of keys.
- Poor partitioning strategy.
- Uneven aggregation workloads.

**Troubleshooting**

1. Open the Spark UI.
2. Identify the slow stage.
3. Compare task duration and input sizes.
4. Inspect shuffle read and write metrics.
5. Review the distribution of join keys.
6. Check whether a small number of keys dominate the data.
7. Review Adaptive Query Execution settings.
8. Consider repartitioning or pre-aggregation where appropriate.
9. Evaluate the join strategy based on table sizes and query plans.

Possible optimization techniques:

- Adaptive Query Execution (AQE).
- Skew join optimization.
- Repartitioning based on suitable keys.
- Pre-aggregation.
- Broadcast joins when one side is sufficiently small.

Do not assume every slow task is caused by data skew. Verify task metrics and the physical plan first.

### 3.9 SHUFFLE_OVERHEAD

**Description**

A Spark operation redistributes data across partitions, resulting in expensive network and disk activity.

Common shuffle operations include:

- `groupBy`
- `distinct`
- `orderBy`
- Joins
- Window functions
- Repartitioning

**Common causes**

- Large datasets.
- Excessive shuffle partitions.
- Data skew.
- Repeated wide transformations.
- Large joins.
- Unnecessary repartitioning.

**Troubleshooting**

1. Inspect the Spark UI.
2. Identify stages with large shuffle read or write.
3. Review the physical query plan.
4. Check the number of partitions.
5. Review join and aggregation strategies.
6. Avoid unnecessary wide transformations.
7. Use broadcast joins when appropriate.

### 3.10 PARTITION_MISMATCH

**Description**

Data is distributed across partitions in a way that does not support efficient processing.

**Common causes**

- Too few partitions.
- Too many partitions.
- Uneven data distribution.
- Incorrect partitioning key.
- Unnecessary repartitioning.

**Troubleshooting**

Check partition count:

```python
df.rdd.getNumPartitions()
```

This example uses the RDD interface exposed by PySpark. Use it only where supported by the execution environment.

Repartition when required:

```python
df = df.repartition(20, "customer_id")
```

Use the actual data volume and execution characteristics to choose an appropriate partition count.

### 3.11 UDF_PERFORMANCE_ISSUE

**Description**

A Python User Defined Function (UDF) performs poorly compared with native Spark expressions.

**Common causes**

- Python execution overhead.
- Row-by-row processing.
- Repeated UDF evaluation.
- Inefficient external library calls.
- Complex serialization.

**Troubleshooting**

1. Identify UDF-heavy transformations.
2. Review the physical query plan.
3. Check execution time.
4. Replace UDF logic with native Spark SQL functions where possible.
5. Avoid unnecessary Python object conversion.
6. Evaluate Pandas UDFs when vectorized processing is appropriate.

Example using a native Spark function:

```python
from pyspark.sql.functions import upper, col

df = df.withColumn(
    "customer_name",
    upper(col("customer_name"))
)
```

Native Spark expressions generally allow Spark to optimize the operation more effectively than ordinary Python UDFs.

### 3.12 DRIVER_OUT_OF_MEMORY

**Description**

The Spark driver runs out of memory while coordinating application execution.

**Common causes**

- Collecting large datasets to the driver.
- Large result sets.
- Excessive driver-side processing.
- Large broadcast metadata.
- Too many objects retained in memory.

**Troubleshooting**

1. Review driver memory metrics.
2. Inspect the failing operation.
3. Check for `collect()` or `toPandas()` on large datasets.
4. Replace driver-side processing with distributed DataFrame operations.
5. Limit result sizes where appropriate.
6. Review application memory usage.

Avoid collecting large distributed datasets into local Python memory.

### 3.13 EXECUTOR_OUT_OF_MEMORY

**Description**

One or more Spark executors run out of memory while processing partitions.

**Common causes**

- Large partitions.
- Memory-intensive joins.
- Large aggregations.
- Data skew.
- Excessive caching.
- Inefficient transformations.

**Troubleshooting**

1. Inspect executor logs.
2. Review failed task details.
3. Check partition sizes.
4. Identify large shuffle operations.
5. Review caching and persistence.
6. Evaluate partitioning and join strategies.
7. Review compute sizing where appropriate.

## 4. PySpark Performance Troubleshooting

When a PySpark operation is slow, inspect:

| Metric | What it indicates |
|---|---|
| Input size | Amount of data processed |
| Output size | Amount of data produced |
| Task duration | Execution time per task |
| Shuffle read | Data received during shuffle |
| Shuffle write | Data written during shuffle |
| Spill | Data moved from memory to disk |
| Executor CPU time | CPU consumption |
| Garbage collection time | JVM memory cleanup overhead |
| Failed tasks | Task-level execution failures |

Useful commands:

```python
df.explain(True)
```

```python
df.printSchema()
```

```python
df.show(10)
```

Use the Spark UI to inspect stages, tasks, executors, and SQL execution plans.

## 5. General PySpark Troubleshooting Checklist

- [ ] Review the complete exception message.
- [ ] Verify the DataFrame schema.
- [ ] Validate column names.
- [ ] Check data types.
- [ ] Inspect null values.
- [ ] Validate join conditions.
- [ ] Check duplicate join keys.
- [ ] Compare input and output row counts.
- [ ] Review partition distribution.
- [ ] Inspect shuffle metrics.
- [ ] Check Spark UI for slow tasks.
- [ ] Review Python UDF usage.
- [ ] Check driver and executor memory.
- [ ] Validate output data after processing.

## 6. Incident Information to Capture

| Field | Description |
|---|---|
| incident_id | Unique incident identifier |
| job_id | Databricks job identifier |
| run_id | Databricks run identifier |
| task_key | Failed task identifier |
| error_type | PySpark error category |
| error_class | Spark error class, if available |
| error_message | Sanitized error message |
| dataframe_operation | Operation that failed |
| source_table | Source table involved |
| target_table | Target table involved |
| stage_id | Spark stage identifier, if available |
| task_id | Spark task identifier, if available |
| timestamp | Time of failure |
| resolution_status | Current incident status |
| resolution | Action taken to resolve the issue |

## 7. Related Runbooks

- `compute.md` — Driver, executor, memory, and Spark resource problems.
- `delta.md` — Delta Lake read, write, and transaction failures.
- `schema.md` — Schema validation and schema evolution.
- `storage.md` — Storage access and file-related failures.
- `streaming.md` — Streaming DataFrame and Structured Streaming problems.