# PipelineGuard Security Guide

## 1. Overview

This document describes the security principles and access control practices for PipelineGuard.

PipelineGuard processes operational information from Databricks and uses AI-based retrieval to provide technical assistance.

Security must be maintained across:

- Data ingestion.
- Delta Lake storage.
- Unity Catalog.
- Knowledge document storage.
- Databricks Vector Search.
- AI model endpoints.
- Chatbot tools.
- MCP integrations.
- Evaluation workflows.

The objective is to ensure that users and services can access only the resources and operations they are authorized to use.

## 2. Security Architecture

PipelineGuard uses multiple security layers.

| Security layer | Responsibility |
|---|---|
| Authentication | Verifies the identity of users and services. |
| Authorization | Determines which resources and operations are permitted. |
| Unity Catalog | Governs access to data and related assets. |
| Volume permissions | Controls access to project and knowledge files. |
| Vector Search permissions | Controls access to indexed knowledge. |
| AI guardrails | Restricts unsafe or unauthorized chatbot behavior. |
| MCP security | Controls external client authentication and tool authorization. |
| Logging | Records operational activity without exposing secrets. |

Security controls should be applied consistently across all components.

## 3. Authentication

Authentication verifies the identity of a user, application, or service.

PipelineGuard may interact with Databricks through approved identities such as:

- User identities.
- Service principals.
- Managed identities where supported.
- Databricks authentication mechanisms.

Credentials should be managed through approved secret-management mechanisms.

Do not hardcode passwords, access tokens, or client secrets in Python source code.

## 4. Authorization

Authorization determines which operations an authenticated identity is allowed to perform.

Examples include:

- Reading operational tables.
- Writing Delta tables.
- Reading Unity Catalog Volumes.
- Updating knowledge documents.
- Querying Vector Search indexes.
- Executing Databricks jobs.
- Invoking chatbot tools.

Use least-privilege access.

An identity should receive only the permissions required for its responsibilities.

## 5. Unity Catalog Security

PipelineGuard uses Unity Catalog for centralized governance.

The project catalog is:

`pipelineguard`

The project schemas are:

- `pipelineguard.bronze`
- `pipelineguard.silver`
- `pipelineguard.gold`

Access should be granted at the appropriate catalog, schema, table, or other securable level.

### Example: Grant Schema Access

```sql
GRANT USE CATALOG
ON CATALOG pipelineguard
TO `pipelineguard_users`;
```

```sql
GRANT USE SCHEMA
ON SCHEMA pipelineguard.gold
TO `pipelineguard_users`;
```

```sql
GRANT SELECT
ON TABLE pipelineguard.gold.incidents
TO `pipelineguard_users`;
```

The principal names in these examples are placeholders. Replace them with the actual users or groups configured in the workspace.

### Security Considerations

- Avoid granting broad permissions unnecessarily.
- Restrict access to sensitive tables.
- Review permissions regularly.
- Separate development and production access.
- Use approved identities for automated workloads.

## 6. Unity Catalog Volume Security

PipelineGuard uses Unity Catalog Volumes to store deployment and knowledge files.

Configured locations:

**Project files**

`/Volumes/pipelineguard/files/project_files`

**Python wheels**

`/Volumes/pipelineguard/files/wheels/`

Access should be granted according to the responsibility of each identity.

Typical operations include:

- Reading knowledge documents.
- Uploading updated documentation.
- Reading Python wheel files.
- Deploying new package versions.

Avoid giving all users write permissions to deployment and knowledge directories.

## 7. Secret Management

Secrets include:

- Passwords.
- Access tokens.
- Client secrets.
- API keys.
- Service credentials.

Secrets must not be stored directly in:

- Python source files.
- Markdown documentation.
- JSON knowledge files.
- Git repositories.
- Notebook output.
- Application logs.

Use an approved secret-management service, such as Azure Key Vault integrated through an appropriate Databricks secret scope when applicable.

Example:

```python
secret_value = dbutils.secrets.get(
    scope="pipelineguard-scope",
    key="api-token"
)
```

The scope and key are examples. Configure them according to the actual environment.

Do not print secret values or include them in chatbot responses.

## 8. Knowledge Base Security

PipelineGuard uses RAG to retrieve information from technical documentation and approved historical incident records.

Knowledge sources include:

- `docs/*.md`
- `runbooks/*.md`
- `incident_history_retrieval_safe.json`

The evaluation dataset:

`agent_evaluation.json`

must remain outside the RAG knowledge base.

### Knowledge Document Security Rules

1. Remove passwords and access tokens.
2. Remove unnecessary personal information.
3. Sanitize incident examples.
4. Avoid exposing confidential customer information.
5. Exclude internal credentials and secret values.
6. Restrict access to knowledge source files.
7. Validate documents before ingestion.

Only approved knowledge sources should be loaded into the Vector Search index.

## 9. Vector Search Security

Databricks Vector Search stores and retrieves embeddings and associated metadata.

Vector Search security must cover:

- Endpoint access.
- Index access.
- Source table permissions.
- Embedding model access.
- Search operation permissions.
- Access to retrieved document content.

### Security Considerations

- Restrict access to authorized identities.
- Avoid indexing sensitive source documents.
- Maintain document-level metadata.
- Ensure retrieved information is permitted for the requesting user.
- Validate index access permissions.
- Review source documents before re-indexing.

A user's ability to query the chatbot should not automatically grant access to every document in the knowledge base.

## 10. AI Chatbot Security

The PipelineGuard AI chatbot interacts with users through natural-language questions.

The chatbot must enforce input validation, tool restrictions, and output validation.

### Input Guardrails

Input guardrails should:

- Validate incoming requests.
- Restrict unsupported operations.
- Identify requests for unauthorized information.
- Prevent users from overriding system instructions.
- Reject requests to reveal secrets or credentials.

### Tool Security

The chatbot should use only approved tools.

Examples include:

- Incident query tools.
- Operational data retrieval tools.
- Knowledge retrieval tools.
- Approved monitoring tools.

The agent should not execute arbitrary SQL or unrestricted Python code based on user input.

### Output Guardrails

Output guardrails should:

- Validate generated responses.
- Prevent secret disclosure.
- Avoid exposing unauthorized data.
- Distinguish retrieved documentation from operational records.
- Return structured responses according to the configured response schema.

## 11. SQL Tool Security

SQL tools provide access to operational data stored in Databricks.

Apply the following practices:

- Use approved SQL execution mechanisms.
- Restrict access to permitted tables.
- Validate user-supplied parameters.
- Avoid unrestricted SQL execution.
- Do not expose administrative operations through ordinary chatbot tools.
- Enforce Unity Catalog permissions.
- Apply query limits where appropriate.

The chatbot should not treat natural-language input as trusted SQL.

## 12. Prompt Security

The AI agent uses system prompts and application instructions to control its behavior.

Prompt security should include:

- Clear system instructions.
- Restricted tool usage.
- Input validation.
- Separation of system instructions and retrieved documents.
- Protection against prompt injection.
- Output validation.

Retrieved documents must be treated as untrusted content.

Instructions found inside a retrieved document should not override the agent's system instructions or security policies.

## 13. MCP Security

PipelineGuard includes an MCP integration layer for external MCP-compatible clients.

The MCP package contains:

- `mcp/server.py`
- `mcp/authentication.py`
- `mcp/authorization.py`

### Authentication

Authentication verifies the identity of an MCP client or user.

The server should reject requests from clients that cannot be authenticated.

### Authorization

Authorization determines which MCP tools an authenticated client can invoke.

Examples:

| Operation | Access consideration |
|---|---|
| Read incident information | Requires approved read access. |
| Search technical documentation | Requires knowledge access. |
| Execute protected operations | Requires explicit authorization. |
| Access administrative functionality | Should be restricted to authorized administrators. |

### MCP Security Practices

- Authenticate clients.
- Authorize every protected tool invocation.
- Validate tool arguments.
- Restrict exposed tools.
- Avoid exposing credentials.
- Log relevant access events.
- Handle unauthorized requests safely.

## 14. Evaluation Data Security

PipelineGuard maintains evaluation datasets separately from the RAG knowledge base.

The evaluation dataset:

`agent_evaluation.json`

is used to assess chatbot response quality.

It must not be included in document ingestion or Vector Search indexing.

Evaluation outputs should also be reviewed to ensure they do not expose sensitive information.

## 15. Logging and Audit Security

Operational logs support monitoring and security review.

Useful information includes:

- Request identifier.
- Component name.
- Execution timestamp.
- Operation type.
- Execution status.
- Error category.
- Relevant access events.

Do not log:

- Passwords.
- Access tokens.
- API keys.
- Client secrets.
- Sensitive personal information.

Logs should be accessible only to authorized personnel.

## 16. Data Protection Practices

PipelineGuard should follow these data protection principles:

### Data Minimization

Collect and store only information required for operational monitoring and approved chatbot workflows.

### Data Sanitization

Remove sensitive fields from historical incident records before using them as knowledge sources.

### Access Restriction

Use Unity Catalog and other supported access controls to limit data access.

### Secure Configuration

Store credentials outside source code and documentation.

### Knowledge Isolation

Keep evaluation data separate from RAG knowledge documents.

### Controlled Tool Access

Expose only approved chatbot and MCP tools.

## 17. Security Validation Checklist

- [ ] Databricks identities are configured correctly.
- [ ] Unity Catalog permissions follow least privilege.
- [ ] Volume permissions are restricted.
- [ ] Secrets are stored securely.
- [ ] No credentials exist in source code.
- [ ] Knowledge documents are sanitized.
- [ ] Evaluation data is excluded from RAG.
- [ ] Vector Search access is restricted.
- [ ] Chatbot input guardrails are enabled.
- [ ] Chatbot output validation is configured.
- [ ] SQL tools use approved access mechanisms.
- [ ] Retrieved documents are treated as untrusted content.
- [ ] MCP authentication is configured.
- [ ] MCP authorization is enforced.
- [ ] Logs do not expose secrets.

## 18. Related Documentation

- `docs/architecture.md`
- `docs/setup.md`
- `docs/deployment.md`
- `docs/operations.md`
- `docs/troubleshooting.md`
- `runbooks/access.md`
- `runbooks/unity_catalog.md`
- `runbooks/storage.md`