# GKE Node NotReady Runbook

## Symptoms
A Kubernetes node reports NotReady.

## Investigation
1. Check nodes: kubectl get nodes
2. Inspect the affected node: kubectl describe node <node-name>
3. Check node conditions and events.
4. Review GKE and Cloud Logging system logs.

## Remediation
1. Check node CPU, memory and disk pressure.
2. Verify node connectivity and kubelet health.
3. Check node pool health.
4. Replace or repair the node if necessary.

## Validation
Confirm the node returns to Ready and workloads are healthy.
