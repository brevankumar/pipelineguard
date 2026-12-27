# Compute Troubleshooting (Synthetic Runbook)

**Document ID:** RB-COMPUTE
**Status:** Demonstration guidance only. Human verification required.

## Typical symptom
`OUT_OF_MEMORY`: OUT_OF_MEMORY: Memory pressure interrupted execution

## Diagnostic checklist
1. Identify the failed job, task and execution timestamp.
2. Review full error details and preceding events, not just the error label.
3. Compare the configuration and successful historical executions.
4. Validate access permissions and data contracts as applicable.
5. Document evidence and request human approval before remediation.

## Suggested next action
Investigate the source of the compute failure and confirm the root cause from operational evidence.

## Safety note
Never automatically delete checkpoints, change permissions, or restart production workloads based only on this document.
