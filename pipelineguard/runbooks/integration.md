# Integration Troubleshooting Runbook

## 1. Purpose

This runbook describes common integration failures between Databricks workloads and external systems.

PipelineGuard uses this knowledge to help users troubleshoot connectivity, authentication, API, database, and messaging integration problems.

Common integration types include:

- REST APIs
- External databases
- JDBC and ODBC connections
- Azure Event Hubs
- Message brokers
- Third-party applications
- External data services

## 2. Common Integration Failures

### 2.1 API Rate Limit — HTTP 429

**Description**

An external API returns HTTP status code `429` when the client sends more requests than the service allows within a defined period.

**Common causes**

- Too many requests within a short period.
- Multiple concurrent jobs calling the same API.
- API quota exceeded.
- Retry logic generating additional requests.
- External service rate limits.

**Troubleshooting**

1. Check the HTTP response status code.
2. Review the API provider's rate-limit policy.
3. Check whether the response contains a `Retry-After` header.
4. Reduce request concurrency when necessary.
5. Implement exponential backoff.
6. Configure a maximum retry count.
7. Use request batching when supported by the API.
8. Avoid retrying indefinitely.

**Recommended handling**

Use bounded retries with exponential backoff and jitter.

Example:

```python
import time
import random

def retry_delay(attempt):
    base_delay = 2 ** attempt
    jitter = random.uniform(0, 1)
    return min(base_delay + jitter, 60)
```

The calling application should also honor the provider's `Retry-After` header when available.

Do not automatically retry every HTTP 4xx response. Errors such as `400`, `401`, `403`, and `404` generally require correcting the request, credentials, or permissions.

For operations that modify external data, use idempotency keys or another mechanism to prevent duplicate operations.

### 2.2 Event Hubs Authentication Failure

**Description**

An application cannot authenticate or obtain the required permissions to communicate with Azure Event Hubs.

**Common causes**

- Invalid connection string.
- Expired or incorrect SAS key.
- Incorrect managed identity configuration.
- Missing Azure RBAC permissions.
- Incorrect namespace or event hub name.
- Authentication method not supported by the configured client.

**Troubleshooting**

1. Confirm the Event Hubs namespace and event hub name.
2. Identify the authentication method being used.
3. If using SAS authentication, verify the key and its validity.
4. If using Microsoft Entra ID, verify the configured identity.
5. Check whether the identity has the required Azure RBAC role.
6. Verify the role assignment scope.
7. Confirm network connectivity to the Event Hubs endpoint.
8. Review the Databricks job logs for authentication errors.

**Common Azure RBAC roles**

| Role | Purpose |
|---|---|
| Azure Event Hubs Data Receiver | Allows receiving events |
| Azure Event Hubs Data Sender | Allows sending events |
| Azure Event Hubs Data Owner | Provides broader data-plane permissions |

Assign only the permissions required by the workload.

A role assignment may be applied at the namespace or event hub scope, depending on the required access.

**Important**

Never print SAS keys, connection strings, access tokens, or client secrets in notebook output or application logs.

### 2.3 SQL Connection Failure

**Description**

A Databricks workload cannot establish a connection to an external SQL database.

Examples include Azure SQL Database, SQL Server, PostgreSQL, and other JDBC-compatible databases.

**Common causes**

- Incorrect hostname or port.
- Incorrect database name.
- Invalid username or password.
- Firewall restrictions.
- Network routing problems.
- TLS or certificate validation errors.
- Database connection limits exceeded.
- Connection timeout.
- Database service unavailable.

**Troubleshooting**

1. Verify the database hostname.
2. Confirm the port and database name.
3. Check network connectivity from the Databricks environment.
4. Verify firewall and network access rules.
5. Confirm that the credentials are valid.
6. Check whether the database requires TLS.
7. Review database connection limits.
8. Check connection and query timeout settings.
9. Review the database-side logs if available.

**Recommended practices**

- Store credentials in an approved secret-management system.
- Use encrypted connections where supported.
- Configure appropriate connection timeouts.
- Avoid opening unnecessary database connections.
- Use connection pooling where appropriate.
- Close connections after completing operations.

### 2.4 External API Timeout

**Description**

A request to an external API does not complete within the configured timeout period.

**Common causes**

- External service is slow.
- Network latency.
- Large request or response payload.
- API server overload.
- Incorrect timeout configuration.
- Connectivity problems.

**Troubleshooting**

1. Check the configured connection timeout.
2. Check the configured request or read timeout.
3. Review API response times.
4. Check whether the service is experiencing an outage.
5. Inspect request and correlation IDs.
6. Test with a smaller request where appropriate.
7. Retry transient failures using bounded retries.
8. Avoid retrying requests that are known to be invalid.

Use separate connection and read timeouts when the client library supports them.

### 2.5 DNS or Network Connectivity Failure

**Description**

The workload cannot resolve an external hostname or establish a network connection.

**Common causes**

- DNS resolution failure.
- Incorrect endpoint hostname.
- Firewall restrictions.
- Private endpoint configuration problems.
- Network routing issues.
- External service unavailable.

**Troubleshooting**

1. Verify the endpoint hostname.
2. Check DNS resolution from the relevant execution environment.
3. Confirm that the destination is reachable.
4. Review firewall and network security rules.
5. Check private endpoint and routing configuration.
6. Confirm that the external service is available.

Do not assume that a successful connection from a developer's laptop proves connectivity from Databricks.

### 2.6 TLS or Certificate Failure

**Description**

The client cannot establish a secure TLS connection with an external service.

**Common causes**

- Expired certificate.
- Untrusted certificate authority.
- Hostname mismatch.
- Incorrect TLS configuration.
- Certificate chain problems.

**Troubleshooting**

1. Check the certificate validity period.
2. Verify that the certificate hostname matches the endpoint.
3. Confirm that the certificate authority is trusted.
4. Review the client's TLS configuration.
5. Check whether the external service recently changed certificates.

Do not disable certificate verification as a permanent workaround.

### 2.7 External Service HTTP 5xx Errors

**Description**

The external service returns a server-side error.

Common status codes include:

| Status code | Meaning |
|---|---|
| 500 | Internal Server Error |
| 502 | Bad Gateway |
| 503 | Service Unavailable |
| 504 | Gateway Timeout |

**Common causes**

- External service outage.
- Server overload.
- Upstream dependency failure.
- Temporary infrastructure issue.

**Troubleshooting**

1. Check the external service's availability.
2. Record the HTTP status code.
3. Capture the request or correlation ID.
4. Retry transient errors using bounded exponential backoff.
5. Respect any `Retry-After` header.
6