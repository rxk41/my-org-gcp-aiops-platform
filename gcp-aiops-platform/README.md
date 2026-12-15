# GCP AIOps Multi-Agent Platform

Multi-agent SRE incident investigation platform built on **Vertex AI (Gemini)**, **Vertex AI Search (RAG)**, **Model Armor**, **Cloud Run**, **API Gateway**, **GKE**, and **Terraform**.

## Architecture
- **Orchestrator Agent (`aiops-orchestrator`)**: Validates prompts via Model Armor, invokes sub-agents over private Cloud Run OIDC endpoints, queries SOP runbooks via Vertex AI Search, and synthesizes Root Cause Analysis (RCA).
- **Log Agent (`aiops-log-agent`)**: Queries Cloud Logging for GKE `ERROR` entries and summarizes stack traces.
- **Monitor Agent (`aiops-monitor-agent`)**: Queries Cloud Monitoring time-series metrics for container memory saturation.

## Quick Start
1. Build and push agent container images to Artifact Registry.
2. Copy `terraform/terraform.tfvars.example` to `terraform/terraform.tfvars` and populate your GCP project details.
3. Provision infrastructure:
   ```bash
   cd terraform
   terraform init
   terraform apply
   ```
