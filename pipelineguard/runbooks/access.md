
# Access and Authentication Troubleshooting Runbook

## 1. Purpose

This runbook provides troubleshooting procedures for authentication and authorization failures in Databricks data engineering environments.

It covers:

- Unity Catalog privileges.
- User and group permissions.
- Service principal authentication.
- Azure managed identities.
- Databricks storage credentials.
- External location permissions.
- Cloud storage access.
- Secret management.

---

## 2. Authentication vs Authorization

### Authentication

Authentication verifies the identity of a user, application, or workload.

Examples:

- Databricks user authentication.
- Service principal authentication.
- Azure managed identity authentication.

### Authorization

Authorization determines whether an authenticated identity is allowed to perform an operation.

Examples:

- Reading a Unity Catalog table.
- Writing to a schema.
- Accessing an external location.
- Creating a storage credential.

### Important Difference

Authentication answers:

"Who are you?"

Authorization answers:

"What are you allowed to do?"

---

## 3. Error: PERMISSION_DENIED

### Description

PERMISSION_DENIED occurs when an identity attempts to access a resource without sufficient permissions.

### Common Causes

- Missing Unity Catalog privileges.
- Missing catalog or schema permissions.
- Missing table SELECT or MODIFY privileges.
- Missing external location permissions.
- Missing cloud storage permissions.
- Incorrect service principal permissions.
- Incorrect group membership.

### Symptoms

- Permission denied exceptions.
- Access denied while reading tables.
- Failed table creation.
- Failed storage read or write operations.
- Databricks job execution failures.

### Troubleshooting Steps

1. Identify the user or service principal executing the operation.
2. Identify the resource being accessed.
3. Check whether the identity has USE CATALOG permission.
4. Check whether the identity has USE SCHEMA permission.
5. Verify SELECT, MODIFY or CREATE TABLE privileges as required.
6. Check external location permissions if cloud storage is involved.
7. Verify cloud-level permissions separately.
8. Review the complete error message.

### Resolution

Grant only the privileges required for the operation.

Example:

GRANT USE CATALOG ON CATALOG pipelineguard
TO `pipelineguard_service_principal`;

GRANT USE SCHEMA ON SCHEMA pipelineguard.gold
TO `pipelineguard_service_principal`;

GRANT SELECT ON TABLE pipelineguard.gold.incidents
TO `pipelineguard_service_principal`;

For write operations, evaluate whether MODIFY or other required privileges are needed.

### Prevention

- Follow least-privilege access.
- Use groups for managing user permissions.
- Review permissions regularly.
- Avoid granting broad administrative privileges unnecessarily.

---

## 4. Unity Catalog Privilege Troubleshooting

### Description

Unity Catalog controls access to catalogs, schemas, tables, volumes, functions and other governed resources.

### Common Causes

- Missing USE CATALOG.
- Missing USE SCHEMA.
- Missing SELECT privilege.
- Missing MODIFY privilege.
- Missing CREATE TABLE privilege.
- Missing READ VOLUME or WRITE VOLUME privileges.
- Missing external location privileges.

### Troubleshooting Steps

1. Identify the catalog and schema.
2. Identify the target object.
3. Identify the executing principal.
4. Inspect existing grants.
5. Verify parent-level privileges.
6. Verify object-level privileges.
7. Check whether the principal inherits permissions through a group.

### Example: Grant Table Read Access

GRANT USE CATALOG ON CATALOG pipelineguard
TO `pipelineguard_service_principal`;

GRANT USE SCHEMA ON SCHEMA pipelineguard.gold
TO `pipelineguard_service_principal`;

GRANT SELECT ON TABLE pipelineguard.gold.incidents
TO `pipelineguard_service_principal`;

### Example: Grant Volume Access

GRANT USE CATALOG ON CATALOG pipelineguard
TO `pipelineguard_service_principal`;

GRANT USE SCHEMA ON SCHEMA pipelineguard.files
TO `pipelineguard_service_principal`;

GRANT READ VOLUME ON VOLUME pipelineguard.files.project_files
TO `pipelineguard_service_principal`;

For upload or write operations, evaluate WRITE VOLUME permissions.

### Prevention

- Define permissions at the appropriate object level.
- Use consistent group-based access control.
- Review grants after organizational or application changes.

---

## 5. Service Principal Authentication Failures

### Description

A service principal is an application identity used by an application or automated workload to authenticate to supported services.

### Common Causes

- Incorrect application client ID.
- Incorrect tenant ID.
- Invalid client secret.
- Expired client secret.
- Incorrect OAuth configuration.
- Service principal not provisioned or authorized in Databricks.
- Missing resource permissions.

### Troubleshooting Steps

1. Identify the application or service principal.
2. Verify the client ID.
3. Verify the tenant ID.
4. Check the client secret validity.
5. Confirm the authentication configuration.
6. Verify that the service principal is authorized in the target workspace.
7. Check Unity Catalog permissions.
8. Check cloud storage permissions when applicable.

### Resolution

Correct the application configuration.

Rotate expired credentials through the approved secret-management process.

Ensure the service principal has the required Databricks and cloud resource permissions.

### Prevention

- Prefer supported workload identity authentication where possible.
- Store secrets securely.
- Rotate credentials according to organizational policy.
- Never hardcode credentials in notebooks or source code.

---

## 6. Azure Managed Identity Access Failures

### Description

An Azure managed identity provides an identity for an Azure resource or supported workload without requiring application-managed credentials.

Databricks can use supported Azure identity integrations to access Azure resources.

### Types of Managed Identity

#### System-assigned Managed Identity

- Created for a specific Azure resource.
- Its lifecycle is associated with that resource.
- Deleted when the associated resource is deleted.

#### User-assigned Managed Identity

- Created as a separate Azure resource.
- Can be assigned to multiple supported resources.
- Has an independent lifecycle.

### Common Causes

- Managed identity not assigned to the required resource.
- Incorrect identity selected.
- Missing Azure RBAC permissions.
- Missing storage data-plane permissions.
- Incorrect storage credential configuration.
- Incorrect access connector configuration.

### Troubleshooting Steps

1. Identify the managed identity being used.
2. Verify the associated Azure resource.
3. Confirm the identity assignment.
4. Check the Azure role assignments.
5. Verify permissions on the storage account or container.
6. Verify the Databricks access connector configuration.
7. Check the Unity Catalog storage credential.
8. Verify the external location configuration.

### Resolution

Assign the correct managed identity.

Grant the required Azure storage permissions.

Correct the Unity Catalog storage credential configuration.

### Prevention

- Prefer managed identities over long-lived client secrets where supported.
- Follow least-privilege RBAC.
- Document identity ownership and permissions.
- Review access connector configurations.

---

## 7. Storage Credential Failures

### Description

A Unity Catalog storage credential represents an authentication mechanism used to access cloud storage.

It can be configured using supported cloud identity mechanisms.

### Common Causes

- Invalid credential configuration.
- Incorrect managed identity.
- Incorrect service principal details.
- Missing cloud storage permissions.
- Credential does not support the intended storage access.

### Troubleshooting Steps

1. Identify the storage credential.
2. Inspect its configured authentication mechanism.
3. Verify the underlying identity.
4. Verify cloud permissions.
5. Check whether the credential can be used by the intended external location.
6. Review the original authentication error.

### Resolution

Correct the identity configuration and required cloud permissions.

Revalidate the storage credential before retrying the operation.

### Prevention

- Use supported identity-based authentication.
- Avoid unnecessary credential duplication.
- Regularly review credential ownership and permissions.

---

## 8. External Location Permission Failures

### Description

An external location associates a cloud storage path with a Unity Catalog storage credential.

### Common Causes

- Missing READ FILES privilege.
- Missing WRITE FILES privilege.
- Incorrect external location URL.
- Incorrect storage credential.
- Missing cloud storage permissions.

### Troubleshooting Steps

1. Identify the external location.
2. Verify the storage URL.
3. Identify its associated storage credential.
4. Verify the identity represented by the credential.
5. Check Unity Catalog grants.
6. Check cloud storage permissions.

### Resolution

Grant the required external location privileges.

Example:

GRANT READ FILES ON EXTERNAL LOCATION pipelineguard_location
TO `pipelineguard_service_principal`;

For write operations, evaluate WRITE FILES privileges.

Also verify the underlying cloud storage permissions.

### Prevention

- Use dedicated external locations.
- Grant access only to approved principals.
- Keep external location ownership documented.

---

## 9. Secret Management Failures

### Description

Secret management failures occur when an application cannot retrieve or use credentials stored in an approved secret-management system.

### Common Causes

- Incorrect secret scope.
- Incorrect secret key.
- Missing access permissions.
- Secret has expired.
- Secret was rotated.
- Incorrect secret-management configuration.

### Troubleshooting Steps

1. Identify the secret scope.
2. Verify the secret key name.
3. Check access permissions.
4. Verify whether the secret has expired or been rotated.
5. Confirm the application is using the correct secret reference.
6. Review authentication logs without exposing secret values.

### Resolution

Correct the secret reference.

Restore authorized access or rotate the secret through the approved process.

### Prevention

- Never print secret values in notebook output.
- Never commit secrets to GitHub.
- Use approved secret-management services.
- Rotate credentials according to policy.

---

## 10. General Access Troubleshooting Checklist

- [ ] Identify the executing identity.
- [ ] Confirm authentication succeeded.
- [ ] Identify the resource being accessed.
- [ ] Verify Unity Catalog privileges.
- [ ] Verify catalog and schema permissions.
- [ ] Verify table or volume permissions.
- [ ] Check storage credential configuration.
- [ ] Check external location permissions.
- [ ] Verify cloud-level permissions.
- [ ] Check secret references where applicable.
- [ ] Review the complete error message.

---

## 11. Information to Capture During an Incident

| Field | Description |
|---|---|
| incident_id | Unique incident identifier |
| error_code | Authentication or authorization error |
| error_message | Complete error message |
| principal | User, group or service principal |
| resource_type | Catalog, schema, table, volume or external location |
| resource_name | Name of the affected resource |
| cloud_provider | Azure, AWS or GCP |
| job_id | Databricks job identifier |
| run_id | Job execution identifier |
| timestamp | Time of failure |
| resolution | Verified resolution, if known |

---

## 12. Related Runbooks

- storage.md
- unity_catalog.md
- integration.md
- orchestration.md

## 13. Important Notes

Authentication and authorization failures must be investigated separately.

A successful cloud identity authentication does not automatically grant access to Unity Catalog resources.

Similarly, Unity Catalog privileges do not replace the underlying cloud storage permissions required by the configured storage identity.

Always verify both identity authentication and resource authorization before recommending a resolution.
