
# Storage Troubleshooting Runbook

## 1. Purpose

This runbook provides troubleshooting procedures for storage-related failures in Databricks data engineering pipelines.

It covers cloud storage access, file paths, Unity Catalog external locations, storage credentials, and Delta Lake storage operations.

Supported storage environments may include:

- Azure Data Lake Storage Gen2 (ADLS)
- Amazon S3
- Google Cloud Storage (GCS)
- Unity Catalog Volumes
- Unity Catalog external locations

---

## 2. Error: PATH_NOT_FOUND

### Description

PATH_NOT_FOUND occurs when a Databricks operation attempts to access a file or directory that cannot be found at the specified location.

### Common Causes

- Incorrect storage path.
- Source directory does not exist.
- Required input file has been deleted or moved.
- Incorrect catalog, schema, or volume name.
- Incorrect cloud storage URI.
- Incorrect case in a case-sensitive path.
- Upstream pipeline has not generated the expected file.

### Symptoms

- FileNotFoundException.
- PATH_NOT_FOUND errors in job logs.
- Failed file reads or writes.
- Pipeline ingestion failure.

### Troubleshooting Steps

1. Capture the complete failing storage path.
2. Check whether the path is correctly formatted.
3. Verify that the file or directory exists.
4. Confirm that the upstream process generated the expected file.
5. Verify the catalog, schema, and volume names when using Unity Catalog Volumes.
6. Check whether the executing identity has permission to access the resource.
7. Review the job logs for the original failure message.

### Resolution

Correct the path if it is invalid.

If the file is missing, verify the upstream ingestion process and restore or regenerate the expected file.

For a Unity Catalog Volume, verify that the path follows this format:

/Volumes/<catalog>/<schema>/<volume>/<file_path>

Example:

/Volumes/pipelineguard/files/project_files/sample.json

### Prevention

- Validate source paths before starting ingestion.
- Maintain consistent naming conventions.
- Verify upstream dependencies.
- Avoid hardcoding environment-specific paths.
- Log source paths during ingestion.

---

## 3. Error: EXTERNAL_LOCATION_UNAVAILABLE

### Description

This error indicates that a Databricks operation cannot successfully access the configured external storage location.

### Common Causes

- Incorrect external location URL.
- Invalid storage credential.
- Missing cloud storage permissions.
- Expired or rotated credentials.
- Cloud storage connectivity issues.
- Incorrect managed identity or service principal configuration.

### Troubleshooting Steps

1. Identify the external location used by the failed operation.
2. Verify its configured storage URL.
3. Check the associated Unity Catalog storage credential.
4. Verify the credential identity.
5. Check the required permissions in the cloud storage account.
6. Review Unity Catalog grants for the executing principal.
7. Check whether the cloud storage resource is available.

### Resolution

Correct the external location URL or storage credential configuration.

Grant the required cloud storage permissions to the configured identity.

Ensure the executing principal has the necessary Unity Catalog privileges.

### Prevention

- Use Unity Catalog to govern external storage.
- Use managed identities or supported service principals.
- Avoid embedding credentials in notebooks.
- Review storage credential permissions regularly.

---

## 4. Error: DELTA_CANNOT_CREATE_LOG_PATH

### Description

This error occurs when a Delta Lake operation cannot create or access the transaction log directory associated with a Delta table.

Delta Lake stores transaction history in the _delta_log directory.

### Common Causes

- Missing write permissions.
- Incorrect table storage location.
- Invalid external location configuration.
- Storage credential problems.
- Underlying storage path is unavailable.
- Conflicting or invalid table configuration.

### Troubleshooting Steps

1. Identify the table involved in the failed operation.
2. Retrieve its storage location.
3. Verify that the storage location exists.
4. Check the associated external location.
5. Validate the storage credential.
6. Verify that the executing identity has the required write permissions.
7. Review the complete Delta error message.

### Resolution

Correct the table storage location if it is incorrect.

Restore the required cloud storage permissions.

Verify that the external location and storage credential are configured correctly.

Retry the operation after validating access.

### Prevention

- Use governed Unity Catalog storage locations.
- Validate write permissions before table creation.
- Avoid manually modifying Delta transaction log files.
- Monitor storage access failures.

---

## 5. General Storage Troubleshooting Checklist

Before resolving a storage failure, verify:

- [ ] Storage path is correct.
- [ ] Source file or directory exists.
- [ ] Upstream process generated the expected data.
- [ ] Unity Catalog external location is configured correctly.
- [ ] Storage credential is valid.
- [ ] Cloud storage permissions are sufficient.
- [ ] Unity Catalog privileges are sufficient.
- [ ] Job logs contain no additional storage errors.

---

## 6. Information to Capture During an Incident

Record the following information when investigating a storage failure:

| Field | Description |
|---|---|
| incident_id | Unique incident identifier |
| error_code | Storage error code |
| error_message | Complete error message |
| job_id | Databricks job identifier |
| run_id | Job execution identifier |
| source_path | Storage path involved |
| storage_type | ADLS, S3, GCS or Unity Catalog Volume |
| table_name | Affected table, if applicable |
| timestamp | Time of failure |
| resolution | Verified resolution, if known |

---

## 7. Related Runbooks

- access.md
- delta.md
- unity_catalog.md
- orchestration.md

## 8. Important Notes

Storage errors can have different underlying causes even when their error codes are similar.

Do not assume every PATH_NOT_FOUND error is caused by missing permissions.

Verify the actual path, storage configuration, upstream dependency, and access permissions before recommending a resolution.
