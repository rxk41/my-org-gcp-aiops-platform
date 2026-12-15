# Runbook: GKE Pod OOMKilled (Exit Code 137)

## Symptoms
- Pod status shows `OOMKilled` or `CrashLoopBackOff` with exit code `137`.
- Cloud Monitoring shows `kubernetes.io/container/memory/used_bytes` hitting the container memory limit.

## Diagnosis
1. Inspect pod events and last termination reason:
   ```bash
   kubectl describe pod <pod-name> -n <namespace>
   ```
2. Check memory limits vs actual usage:
   ```bash
   kubectl top pods -n <namespace>
   ```

## Remediation
1. Increase memory limits and requests in the Deployment manifest (`k8s/order-api.yaml`).
2. Roll out the updated deployment:
   ```bash
   kubectl rollout restart deployment/order-api -n <namespace>
   ```
