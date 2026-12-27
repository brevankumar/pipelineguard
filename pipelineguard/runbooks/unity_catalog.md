# Unity Catalog Troubleshooting (Synthetic Runbook)

**Document ID:** RB-UNITY_CATALOG
**Status:** Demonstration guidance only. Human verification required.

## Typical symptom
`EXTERNAL_LOCATION_UNAVAILABLE`: EXTERNAL_LOCATION_UNAVAILABLE: External location path is unavailable

## Diagnostic checklist
1. Identify the failed job, task and execution timestamp.
2. Review full error details and preceding events, not just the error label.
3. Compare the configuration and successful historical executions.
4. Validate access permissions and data contracts as applicable.
5. Document evidence and request human approval before remediation.

## Suggested next action
Investigate the source of the unity_catalog failure and confirm the root cause from operational evidence.

## Safety note
Never automatically delete checkpoints, change permissions, or restart production workloads based only on this document.
