# Schema Troubleshooting Runbook

## 1. Purpose

This runbook describes common schema-related problems in Databricks and Delta Lake pipelines.

A schema defines the structure of a dataset, including:

- Column names.
- Data types.
- Nullable properties.
- Nested structures.
- Field metadata.

PipelineGuard uses this knowledge to help users troubleshoot schema mismatches, schema drift, missing columns, incompatible data types, and schema evolution failures.

## 2. Schema Management in Databricks

A DataFrame schema defines the structure of its records.

Example:

```python
df.printSchema()
```

Example output:

```text
root
 |-- customer_id: integer (nullable = true)
 |-- customer_name: string (nullable = true)
 |-- amount: double (nullable = true)
 |-- transaction_date: date (nullable = true)
```

Important schema concepts:

| Concept | Description |
|---|---|
| Column name | Name of a field |
| Data type | Type of data stored in a field |
| Nullable | Indicates whether a field can contain null values |
| Schema enforcement | Validates incoming data against the target schema |
| Schema evolution | Allows supported schema changes |
| Schema drift | Unexpected changes in incoming data structure |
| Nested schema | Structure containing structs, arrays, or maps |

## 3. Common Schema Failures

### 3.1 SCHEMA_MISMATCH

**Description**

Incoming data does not match the expected schema of the target table.

Example:

Expected schema:

```text
customer_id: INT
amount: DOUBLE
```

Incoming schema:

```text
customer_id: STRING
amount: STRING
```

**Common causes**

- Source data type changed.
- Incorrect schema definition.
- Unexpected source values.
- Inconsistent file formats.
- Upstream transformation changed the schema.

**Troubleshooting**

1. Inspect the incoming DataFrame schema.
2. Inspect the target table schema.
3. Compare column names and data types.
4. Identify incompatible fields.
5. Check upstream transformations.
6. Apply explicit conversions where appropriate.
7. Validate the output before writing.

Useful commands:

```python
df.printSchema()
```

```sql
DESCRIBE TABLE pipelineguard.silver.customer_data;
```

### 3.2 SCHEMA_EVOLUTION_FAILURE

**Description**

A write operation fails because the incoming schema contains changes that are not permitted by the target table configuration.

**Common causes**

- New columns introduced by the source.
- Incompatible data type changes.
- Schema evolution not enabled.
- Unsupported schema changes.
- Incorrect target table definition.

**Troubleshooting**

1. Identify the changed columns.
2. Compare source and target schemas.
3. Determine whether the change is expected.
4. Confirm whether the target table should accept the change.
5. Review Delta Lake schema evolution settings.
6. Validate downstream consumers before applying changes.

Example:

```python
df.write \
    .format("delta") \
    .mode("append") \
    .option("mergeSchema", "true") \
    .saveAsTable("pipelineguard.silver.customer_data")
```

`mergeSchema` allows supported schema additions during the write. It should not be enabled blindly for every pipeline.

### 3.3 MISSING_COLUMN

**Description**

A required column is missing from the incoming dataset or target table.

**Common causes**

- Source system removed a field.
- Incorrect column mapping.
- Upstream transformation omitted a field.
- Source file has an unexpected structure.
- Incorrect table version or schema reference.

**Troubleshooting**

1. Inspect the source schema.
2. Identify the missing field.
3. Review upstream transformations.
4. Check whether the source system changed.
5. Determine whether the field is mandatory.
6. Restore the field or update the pipeline mapping.
7. Validate downstream dependencies.

Example:

```python
required_columns = [
    "customer_id",
    "customer_name",
    "amount"
]

missing_columns = [
    column
    for column in required_columns
    if column not in df.columns
]

print(missing_columns)
```

### 3.4 UNEXPECTED_COLUMN

**Description**

The incoming dataset contains columns that are not part of the expected schema.

**Common causes**

- Source system added new fields.
- Extra columns in CSV or JSON files.
- Incorrect source mapping.
- Unexpected nested attributes.

**Troubleshooting**

1. Compare incoming and expected schemas.
2. Identify additional columns.
3. Determine whether the columns are required.
4. Review the source-system change.
5. Update the schema contract if approved.
6. Ignore or remove unexpected columns only when the pipeline requirements permit it.

Example:

```python
expected_columns = {
    "customer_id",
    "customer_name",
    "amount"
}

unexpected_columns = [
    column
    for column in df.columns
    if column not in expected_columns
]
```

### 3.5 DATA_TYPE_CHANGE

**Description**

An existing column changes its data type between source deliveries or pipeline executions.

Example:

Previous data:

```text
customer_id: INTEGER
```

New data:

```text
customer_id: STRING
```

**Common causes**

- Source application changes.
- Incorrect file generation.
- Schema inference differences.
- Numeric values containing non-numeric characters.
- Changes in source database definitions.

**Troubleshooting**

1. Compare current and previous schemas.
2. Identify changed columns.
3. Inspect representative source values.
4. Determine the intended data type.
5. Apply explicit casting when safe.
6. Check whether existing target data is compatible.
7. Validate downstream transformations.

Do not automatically convert every data type change. Some conversions can lose information.

### 3.6 SCHEMA_DRIFT

**Description**

Schema drift occurs when the structure of incoming data changes over time without corresponding updates to the pipeline's expected schema.

Example:

| Version | Columns |
|---|---|
| Day 1 | customer_id, name, amount |
| Day 2 | customer_id, name, amount, email |
| Day 3 | customer_id, name, amount, email, status |

**Common causes**

- Source application deployment.
- New business requirements.
- Optional fields introduced.
- Source database modifications.
- Different file producers generating inconsistent schemas.

**Troubleshooting**

1. Compare incoming schema with the approved schema.
2. Identify added, removed, or modified fields.
3. Determine whether the change is expected.
4. Check the source-system release history.
5. Update the schema contract when approved.
6. Validate downstream tables and consumers.
7. Monitor subsequent ingestion batches.

### 3.7 NULLABILITY_MISMATCH

**Description**

A required non-null field receives null values.

**Common causes**

- Missing source values.
- Incorrect column mapping.
- Failed transformations.
- Incomplete records.
- Unexpected source-system behavior.

**Troubleshooting**

1. Identify the affected column.
2. Count null records.
3. Inspect sample records.
4. Determine whether null values are valid.
5. Apply an approved default or reject invalid records.
6. Monitor null counts in future batches.

Example:

```python
from pyspark.sql.functions import col, count, when

df.select(
    count(
        when(col("customer_id").isNull(), 1)
    ).alias("null_customer_ids")
).show()
```

### 3.8 NESTED_SCHEMA_MISMATCH

**Description**

A nested JSON, struct, array, or map structure does not match the expected schema.

Example:

Expected structure:

```text
customer
  customer_id: integer
  customer_name: string
```

Incoming structure:

```text
customer
  customer_id: string
  name: string
```

**Common causes**

- Nested field renamed.
- Nested field removed.
- Incorrect JSON structure.
- Different source versions.
- Array elements contain inconsistent structures.

**Troubleshooting**

1. Inspect the complete nested schema.
2. Compare nested field names and types.
3. Validate representative source records.
4. Check JSON parsing configuration.
5. Update the parsing schema if approved.
6. Verify downstream field references.

Useful command:

```python
df.printSchema()
```

### 3.9 SCHEMA_INFERENCE_ERROR

**Description**

Spark cannot correctly infer the schema of incoming files or records.

**Common causes**

- Empty input files.
- Inconsistent JSON records.
- Mixed data types.
- Malformed input.
- Incorrect file format.
- Insufficient sampling for schema inference.

**Troubleshooting**

1. Verify that the input file is not empty.
2. Inspect representative records.
3. Check the file format.
4. Identify inconsistent field types.
5. Define an explicit schema when appropriate.
6. Validate parsed records.

Example:

```python
from pyspark.sql.types import (
    StructType,
    StructField,
    IntegerType,
    StringType,
    DoubleType
)

schema = StructType([
    StructField("customer_id", IntegerType(), True),
    StructField("customer_name", StringType(), True),
    StructField("amount", DoubleType(), True)
])

df = spark.read \
    .schema(schema) \
    .json("/path/to/customer_data")
```

## 4. Schema Validation Best Practices

### Define expected schemas

Avoid relying entirely on automatic schema inference for important production pipelines.

### Validate before writing

Check the incoming schema before writing to Bronze, Silver, or Gold tables.

### Track schema changes

Maintain information about:

- Previous schema.
- Current schema.
- Added columns.
- Removed columns.
- Modified data types.
- Schema validation result.

### Control schema evolution

Allow only approved schema changes.

### Protect downstream consumers

Before changing a production table schema, verify the impact on:

- SQL queries.
- Databricks notebooks.
- Dashboards.
- Machine learning applications.
- External integrations.
- Downstream pipelines.

## 5. General Schema Troubleshooting Checklist

- [ ] Incoming schema inspected.
- [ ] Target schema inspected.
- [ ] Missing columns identified.
- [ ] Unexpected columns identified.
- [ ] Data type changes identified.
- [ ] Nullability checked.
- [ ] Nested fields validated.
- [ ] Schema inference reviewed.
- [ ] Upstream source changes investigated.
- [ ] Schema evolution approval verified.
- [ ] Downstream dependencies checked.
- [ ] Data validated before writing.

## 6. Incident Information to Capture

| Field | Description |
|---|---|
| incident_id | Unique incident identifier |
| source_table | Source table or dataset |
| target_table | Target table |
| source_system | Originating system |
| error_type | Schema mismatch, drift, or other error |
| column_name | Affected column |
| expected_data_type | Expected data type |
| actual_data_type | Incoming data type |
| expected_schema | Expected schema representation |
| actual_schema | Incoming schema representation |
| job_id | Databricks job identifier |
| run_id | Databricks run identifier |
| timestamp | Time of failure |
| resolution_status | Current incident status |
| resolution | Action taken to resolve the issue |

## 7. Related Runbooks

- `delta.md` — Delta Lake schema enforcement and schema evolution.
- `pyspark.md` — DataFrame column and data type errors.
- `storage.md` — Source file and storage problems.
- `orchestration.md` — Workflow and task execution failures.
- `streaming.md` — Schema changes in streaming sources.