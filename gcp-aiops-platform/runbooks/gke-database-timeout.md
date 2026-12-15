# GKE Database Timeout Runbook

## Symptoms
An application reports database connection timeouts.

## Investigation
1. Check application logs.
2. Verify Cloud SQL instance status.
3. Check database connectivity and network routes.
4. Verify credentials and Secret Manager configuration.
5. Review connection limits and database metrics.

## Remediation
1. Confirm the database is available.
2. Verify the application connection string.
3. Check firewall and private IP connectivity.
4. Review connection pool settings.
5. Restart affected workloads only if necessary.

## Validation
Confirm the application can connect to the database and complete requests.
