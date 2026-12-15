# Order API HTTP 503 Runbook

## Symptoms
The Order API returns HTTP 503.

## Investigation
1. Check pods: kubectl get pods -n <namespace>
2. Check service: kubectl get svc -n <namespace>
3. Check endpoints: kubectl get endpoints -n <namespace>
4. Inspect pod logs and events.
5. Check Istio VirtualService and DestinationRule configuration.

## Remediation
1. Verify application health and readiness probes.
2. Confirm service selectors and target ports.
3. Verify Istio mTLS and routing configuration.
4. Restore the last healthy application version if needed.

## Validation
Confirm the Order API returns HTTP 200.
