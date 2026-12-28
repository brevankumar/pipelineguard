# Unity Catalog Troubleshooting Runbook

## 1. Purpose

This runbook describes common Unity Catalog configuration, access, governance, and storage-related problems in Databricks.

Unity Catalog provides centralized governance for data and AI assets across Databricks workspaces.

It manages access to:

- Catalogs.
- Schemas.
- Tables.
- Views.
- Volumes.
- Functions.
- Models.
- External locations.
- Storage credentials.

PipelineGuard uses this knowledge to help users troubleshoot Unity Catalog errors and understand the relationship between Databricks identities, permissions, and cloud storage.

## 2. Unity Catalog Architecture

Unity Catalog follows a three-level namespace for tables and views.

```text
Unity Catalog Metastore
        |
        v
     Catalog
        |
        v
      Schema
        |
        v
 Table / View / Volume / Function
```

Example:

```text
pipelineguard.gold.incidents
```

| Level | Example | Responsibility |
|---|---|---|
| Catalog | pipelineguard | Top-level data organization |
| Schema | gold | Groups related objects |
| Table | incidents | Stores structured data |

A fully qualified table name follows this structure:

```text
catalog.schema.table
```

## 3. Important Unity Catalog Components

### 3.1 Metastore

A metastore is the top-level container for Unity Catalog metadata and governance.

It manages metadata and access controls for registered data assets.

Common problems:

- Workspace not assigned to a metastore.
- Incorrect metastore configuration.
- Missing metastore privileges.
- Region or workspace configuration mismatch.

Troubleshooting:

1. Verify that the workspace is assigned to a Unity Catalog metastore.
2. Confirm the metastore is available.
3. Check the user's metastore privileges.
4. Verify workspace and metastore configuration.

### 3.2 Catalog

A catalog is the top-level organizational container for schemas.

Example:

```sql
CREATE CATALOG IF NOT EXISTS pipelineguard;
```

Common problems:

- Catalog does not exist.
- User lacks catalog privileges.
- Incorrect catalog name.
- Catalog is inaccessible from the workspace.

Troubleshooting:

```sql
SHOW CATALOGS;
```

Check privileges:

```sql
SHOW GRANTS ON CATALOG pipelineguard;
```

Example grants:

```sql
GRANT USE CATALOG
ON CATALOG pipelineguard
TO `data_engineers`;
```

A user generally needs `USE CATALOG` to access objects within the catalog, in addition to the required privileges on lower-level objects.

### 3.3 Schema

A schema organizes tables, views, volumes, and other objects inside a catalog.

Example:

```sql
CREATE SCHEMA IF NOT EXISTS pipelineguard.gold;
```

Common problems:

- Schema does not exist.
- Missing `USE SCHEMA` privilege.
- Incorrect schema reference.
- Object created in the wrong schema.

Troubleshooting:

```sql
SHOW SCHEMAS IN pipelineguard;
```

Check grants:

```sql
SHOW GRANTS ON SCHEMA pipelineguard.gold;
```

Example:

```sql
GRANT USE SCHEMA
ON SCHEMA pipelineguard.gold
TO `data_engineers`;
```

### 3.4 Tables and Views

Unity Catalog manages table and view metadata and their access permissions.

Example:

```sql
SHOW TABLES IN pipelineguard.gold;
```

Inspect a table:

```sql
DESCRIBE TABLE pipelineguard.gold.incidents;
```

Common problems:

- Table not found.
- Missing `SELECT` privilege.
- Incorrect fully qualified table name.
- Schema mismatch.
- Table ownership or permission issue.

Example grant:

```sql
GRANT SELECT
ON TABLE pipelineguard.gold.incidents
TO `data_engineers`;
```

### 3.5 Volumes

Volumes provide governed access to files in Unity Catalog.

They can be used for storing:

- JSON files.
- CSV files.
- Markdown documents.
- Configuration files.
- Python wheel packages.
- Other supported file formats.

Volume path format:

```text
/Volumes/catalog/schema/volume/
```

PipelineGuard example:

```text
/Volumes/pipelineguard/files/project_files/
```

Common problems:

- Volume does not exist.
- Missing `READ VOLUME` privilege.
- Missing `WRITE VOLUME` privilege.
- Incorrect volume path.
- File does not exist.

Troubleshooting:

```sql
SHOW VOLUMES IN pipelineguard.files;
```

Check permissions:

```sql
SHOW GRANTS ON VOLUME pipelineguard.files.project_files;
```

Example grants:

```sql
GRANT READ VOLUME
ON VOLUME pipelineguard.files.project_files
TO `data_engineers`;
```

```sql
GRANT WRITE VOLUME
ON VOLUME pipelineguard.files.project_files
TO `data_engineers`;
```

### 3.6 External Locations

An external location connects a cloud storage path with a Unity Catalog storage credential.

It provides governed access to external cloud storage.

Example architecture:

```text
Databricks Workload
        |
        v
Unity Catalog
        |
        v
External Location
        |
        v
Storage Credential
        |
        v
Cloud Storage
```

An external location contains:

- A cloud storage path.
- A storage credential.
- Access permissions.

Example:

```sql
CREATE EXTERNAL LOCATION IF NOT EXISTS project_external_location
URL 'abfss://data@storageaccount.dfs.core.windows.net/'
WITH (STORAGE CREDENTIAL project_storage_credential);
```

The example assumes that the storage credential already exists and the executing principal has the required privileges.

Common problems:

- External location does not exist.
- Incorrect cloud storage URL.
- Missing storage credential.
- Cloud identity lacks storage permissions.
- Missing `READ FILES` or `WRITE FILES` privileges.
- Incorrect storage configuration.

Troubleshooting:

```sql
SHOW EXTERNAL LOCATIONS;
```

Inspect grants:

```sql
SHOW GRANTS ON EXTERNAL LOCATION project_external_location;
```

### 3.7 Storage Credentials

A storage credential represents the authentication mechanism Unity Catalog uses to access external cloud storage.

Depending on the cloud provider and configuration, it can use:

- Azure managed identity.
- Azure service principal.
- AWS IAM role.
- GCP service account.

Common problems:

- Invalid credential configuration.
- Expired credentials.
- Incorrect identity.
- Missing cloud storage permissions.
- Incorrect credential type.

Troubleshooting:

1. Identify the cloud provider.
2. Verify the storage credential configuration.
3. Identify the underlying cloud identity.
4. Verify that the identity has the required storage permissions.
5. Check the external location configuration.
6. Test access using an authorized operation.

Do not expose secrets, keys, or tokens during troubleshooting.

## 4. Unity Catalog Permission Model

Unity Catalog uses privileges to control access to governed objects.

Common privileges:

| Privilege | Purpose |
|---|---|
| USE CATALOG | Allows access to a catalog |
| USE SCHEMA | Allows access to a schema |
| SELECT | Reads table or view data |
| MODIFY | Modifies table data |
| CREATE TABLE | Creates tables in a schema |
| CREATE VOLUME | Creates volumes in a schema |
| READ VOLUME | Reads files from a volume |
| WRITE VOLUME | Writes files to a volume |
| READ FILES | Reads files through an external location |
| WRITE FILES | Writes files through an external location |
| CREATE EXTERNAL LOCATION | Creates external locations, subject to required privileges |

The exact privileges required depend on the operation and object type.

### Example: Grant table access

```sql
GRANT USE CATALOG
ON CATALOG pipelineguard
TO `data_engineers`;

GRANT USE SCHEMA
ON SCHEMA pipelineguard.gold
TO `data_engineers`;

GRANT SELECT
ON TABLE pipelineguard.gold.incidents
TO `data_engineers`;
```

A successful table read generally requires the relevant privileges at the catalog, schema, and table levels.

## 5. Common Unity Catalog Errors

### 5.1 PERMISSION_DENIED

**Description**

A user, group, service principal, or workload attempts an operation without the required privileges.

**Common causes**

- Missing `USE CATALOG`.
- Missing `USE SCHEMA`.
- Missing `SELECT`.
- Missing `MODIFY`.
- Missing volume permissions.
- Missing external location permissions.
- Incorrect identity.

**Troubleshooting**

1. Identify the principal executing the operation.
2. Identify the object being accessed.
3. Check the required privilege.
4. Inspect inherited and direct grants.
5. Verify the principal's group membership.
6. Grant only the necessary permissions.

### 5.2 CATALOG_NOT_FOUND

**Description**

The referenced catalog cannot be found.

**Common causes**

- Incorrect catalog name.
- Catalog not created.
- Workspace or metastore configuration issue.
- Incorrect environment.

**Troubleshooting**

```sql
SHOW CATALOGS;
```

Verify the catalog name and workspace configuration.

### 5.3 SCHEMA_NOT_FOUND

**Description**

The referenced schema does not exist or is inaccessible.

**Common causes**

- Incorrect schema name.
- Schema not created.
- Incorrect catalog reference.
- Insufficient privileges.

**Troubleshooting**

```sql
SHOW SCHEMAS IN pipelineguard;
```

Verify the catalog and schema names.

### 5.4 TABLE_OR_VIEW_NOT_FOUND

**Description**

A query references a table or view that cannot be resolved.

**Common causes**

- Incorrect fully qualified table name.
- Table does not exist.
- Object created in another schema.
- Incorrect environment.
- Insufficient access.

**Troubleshooting**

```sql
SHOW TABLES IN pipelineguard.gold;
```

Inspect the object:

```sql
DESCRIBE TABLE pipelineguard.gold.incidents;
```

### 5.5 VOLUME_NOT_FOUND

**Description**

A file operation references a volume that does not exist or cannot be resolved.

**Common causes**

- Incorrect catalog name.
- Incorrect schema name.
- Incorrect volume name.
- Volume not created.
- Insufficient access.

**Troubleshooting**

```sql
SHOW VOLUMES IN pipelineguard.files;
```

Verify the complete volume path:

```text
/Volumes/pipelineguard/files/project_files/
```

### 5.6 EXTERNAL_LOCATION_PERMISSION_DENIED

**Description**

The executing principal cannot access a configured external location.

**Common causes**

- Missing `READ FILES`.
- Missing `WRITE FILES`.
- Incorrect external location privileges.
- Underlying cloud identity lacks permissions.

**Troubleshooting**

1. Identify the external location.
2. Check Unity Catalog grants.
3. Verify the storage credential.
4. Check cloud storage permissions.
5. Confirm the target path.
6. Retry using an authorized identity.

### 5.7 STORAGE_CREDENTIAL_CONFIGURATION_ERROR

**Description**

Unity Catalog cannot use the configured storage credential to authenticate to cloud storage.

**Common causes**

- Incorrect identity configuration.
- Invalid service principal credentials.
- Incorrect IAM role.
- Missing cloud storage permissions.
- Incorrect storage credential type.

**Troubleshooting**

1. Identify the credential type.
2. Inspect the configured cloud identity.
3. Verify identity permissions.
4. Check the storage path.
5. Validate the external location.
6. Review cloud provider authentication logs.

### 5.8 METASTORE_CONFIGURATION_ERROR

**Description**

The workspace cannot access the expected Unity Catalog metastore.

**Common causes**

- Workspace not assigned to a metastore.
- Incorrect metastore configuration.
- Metastore unavailable.
- Missing administrative permissions.

**Troubleshooting**

1. Verify workspace-to-metastore assignment.
2. Confirm metastore availability.
3. Review administrative configuration.
4. Verify the user's access.

## 6. Azure Identity Integration

Azure Databricks can use managed identities and service principals for authentication to Azure resources.

### 6.1 Managed Identity

A managed identity is an identity managed by Microsoft Entra ID for authenticating applications and Azure resources.

Types:

| Type | Description |
|---|---|
| System-assigned | Created with and tied to an Azure resource |
| User-assigned | Created independently and can be associated with multiple resources |

### 6.2 Access Connector for Azure Databricks

An Azure Databricks Access Connector provides a managed identity that can be used for secure access to Azure resources.

Example architecture:

```text
Azure Databricks
       |
       v
Access Connector
       |
       v
Managed Identity
       |
       v
Unity Catalog Storage Credential
       |
       v
External Location
       |
       v
Azure Data Lake Storage
```

Common problems:

- Incorrect Access Connector resource.
- Wrong managed identity selected.
- Missing Azure RBAC role.
- Incorrect storage account.
- Missing container permissions.

Troubleshooting:

1. Identify the Access Connector.
2. Verify its managed identity.
3. Check Azure role assignments.
4. Confirm the correct storage account and container.
5. Verify the Unity Catalog storage credential.
6. Check the external location configuration.

### 6.3 Azure Key Vault and Secret Management

Azure Key Vault securely stores application secrets, passwords, and keys.

Databricks applications may access approved secrets through configured secret scopes.

Common problems:

- Secret not found.
- Incorrect secret scope.
- Missing Key Vault permissions.
- Expired credentials.
- Incorrect scope configuration.

Troubleshooting:

1. Verify the secret scope name.
2. Confirm the secret exists.
3. Check the configured Key Vault integration.
4. Verify the required permissions.
5. Confirm the credential is valid.

Never print secret values in notebook output.

## 7. Unity Catalog Troubleshooting Checklist

- [ ] Workspace assigned to the expected metastore.
- [ ] Catalog exists.
- [ ] Schema exists.
- [ ] Table or view exists.
- [ ] Volume exists.
- [ ] Fully qualified object names verified.
- [ ] Executing identity identified.
- [ ] Required Unity Catalog privileges checked.
- [ ] External location verified.
- [ ] Storage credential verified.
- [ ] Underlying cloud identity permissions checked.
- [ ] Cloud storage path validated.
- [ ] Secrets protected.
- [ ] Access tested using the intended workload identity.

## 8. Incident Information to Capture

| Field | Description |
|---|---|
| incident_id | Unique incident identifier |
| workspace_id | Databricks workspace identifier |
| metastore | Unity Catalog metastore |
| catalog | Catalog involved |
| schema | Schema involved |
| object_name | Table, volume, or other object |
| object_type | Table, view, volume, external location, or credential |
| principal | User, group, or service principal |
| error_type | Permission, configuration, or object-not-found error |
| error_message | Sanitized error message |
| cloud_provider | Azure, AWS, or GCP |
| storage_path | Relevant path without sensitive information |
| job_id | Databricks job identifier |
| run_id | Databricks run identifier |
| timestamp | Time of failure |
| resolution_status | Current incident status |
| resolution | Action taken to resolve the issue |

## 9. Security Considerations

- Follow least-privilege access.
- Prefer managed identities or supported workload identities where appropriate.
- Avoid embedding credentials in notebooks.
- Store secrets in approved secret-management systems.
- Do not expose access tokens or storage keys in logs.
- Review external location permissions regularly.
- Separate development, testing, and production access.
- Audit access to sensitive data assets.

## 10. Related Runbooks

- `access.md` — Authentication and authorization.
- `storage.md` — Cloud storage access and connectivity.
- `integration.md` — External service authentication.
- `delta.md` — Delta Lake tables and schema problems.
- `schema.md` — Schema validation and evolution.
- `orchestration.md` — Databricks job and workflow failures.