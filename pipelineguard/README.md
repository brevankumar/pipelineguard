# PipelineGuard
### AI-Powered Data Platform Observability & Intelligent Incident Resolution

## Business Problem

Modern enterprises depend on complex data pipelines to power
business intelligence, analytics, and AI-driven applications.

However, maintaining the reliability of these pipelines is
a significant operational challenge.

Data engineering teams frequently encounter:

- **Pipeline Failures:** Unexpected job failures caused by
  schema changes, missing data, permission issues, and
  infrastructure errors.

- **Prolonged Incident Resolution:** Engineers must manually
  investigate execution logs, compare historical runs, and
  search troubleshooting documentation to identify root causes.

- **Limited Operational Visibility:** Job execution metrics,
  pipeline events, and cost information are distributed
  across multiple monitoring interfaces.

- **Performance Degradation:** Slow-running pipelines can
  delay downstream analytics and critical business reporting.

- **Uncontrolled Compute Costs:** Unexpected workload behavior
  can increase data processing expenses without timely detection.

- **Knowledge Silos:** Historical incident resolutions and
  troubleshooting expertise are often scattered across
  documentation and individual team members.

These challenges increase operational complexity, delay
data availability, and reduce engineering productivity.

Organizations need an intelligent, centralized approach
to monitoring data pipelines and accelerating incident investigation.

---

## Proposed Solution

**PipelineGuard** is an AI-powered Data Platform Operations
Copilot designed to transform traditional pipeline monitoring
into intelligent, evidence-driven incident investigation.

Built using **Databricks, Delta Lake, PySpark, Generative AI,
Retrieval-Augmented Generation (RAG), and Model Context Protocol
(MCP)**, PipelineGuard combines operational telemetry,
historical execution data, and troubleshooting knowledge
into a unified investigation platform.

### Core Capabilities

**1. Centralized Pipeline Observability**

Collects and organizes Databricks job executions, pipeline
event logs, and available billing telemetry into a
Delta Lake-based monitoring lakehouse.

**2. Automated Failure & Anomaly Detection**

Identifies failed executions, abnormal processing durations,
and unexpected compute-cost patterns using configurable
detection rules and historical baselines.

**3. AI-Powered Root Cause Investigation**

Uses an intelligent AI agent to analyze execution failures,
inspect error messages, compare historical job behavior,
and identify likely root causes.

**4. Context-Aware Troubleshooting with RAG**

Retrieves relevant operational runbooks, troubleshooting
documentation, and historical incident records to generate
evidence-backed recommendations.

**5. Tool-Driven Investigation with MCP**

Exposes authorized operational tools through the Model
Context Protocol, enabling AI agents to retrieve job
history, investigate failures, and access monitoring data.

**6. AI Quality Evaluation & Observability**

Uses MLflow-based evaluation and tracing to assess
diagnostic quality, retrieval relevance, tool usage,
and agent behavior.

**7. Automated Deployment & CI/CD**

Implements modular Python components, automated testing,
Databricks deployment bundles, and GitHub Actions
to support repeatable deployments.

---

## Business Value

PipelineGuard is designed to help organizations:

- **Accelerate Incident Investigation:** Reduce repetitive
  manual log analysis and troubleshooting activities.

- **Improve Data Reliability:** Detect pipeline failures
  and abnormal execution patterns earlier.

- **Increase Engineering Productivity:** Enable engineers
  to focus on resolving issues instead of searching
  across disconnected monitoring tools.

- **Improve Cost Visibility:** Surface unusual compute
  consumption and support cost investigations.

- **Preserve Operational Knowledge:** Transform historical
  incident documentation into reusable troubleshooting guidance.

- **Enable Scalable DataOps:** Establish a foundation
  for AI-assisted monitoring and incident management.

### Expected Outcome

A centralized AI-powered operational assistant that helps
data engineering teams understand:

**What failed? Why did it fail? What evidence supports the
diagnosis? What actions should be taken next?**

PipelineGuard focuses on evidence-based recommendations
with human oversight, rather than uncontrolled
automated remediation.

## Local Development

### Terminal 1 — Start the Backend API

```powershell
Set-Location "D:\2026\POC's and Projects\Pipelineguard\pipelineguard"
.\.venv\Scripts\python.exe -m uvicorn pipelineguard.api.main:app --reload --host 0.0.0.0 --port 8000
```

### Terminal 2 — Start the Frontend

```powershell
Set-Location "D:\2026\POC's and Projects\Pipelineguard\pipelineguard\frontend"
& "C:\Program Files\nodejs\npm.cmd" run dev
```

### Prerequisites

- Python 3.11 or newer
- A compatible JDK (`JAVA_HOME` set to the JDK directory)
- Node.js available on `PATH`
- Windows PySpark: set `HADOOP_HOME` to a Hadoop directory containing `bin\winutils.exe`
