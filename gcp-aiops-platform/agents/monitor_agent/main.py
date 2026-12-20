
import os
import time

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from google.cloud import monitoring_v3

from common.llm import generate_reasoning
from common.rag import search_runbooks


app = FastAPI(title="AIOps Monitoring Agent")

PROJECT_ID = os.getenv("PROJECT_ID")


class MetricRequest(BaseModel):
    namespace: str = Field(
        default="default",
        pattern=r"^[a-z0-9]([-a-z0-9]*[a-z0-9])?$"
    )
    lookback_minutes: int = Field(
        default=30,
        ge=1,
        le=1440
    )


# 1. Fetch container memory metrics from Cloud Monitoring
def fetch_container_metrics(
    namespace: str,
    lookback_minutes: int
) -> list[str]:

    if not PROJECT_ID:
        raise RuntimeError("PROJECT_ID is not configured")

    client = monitoring_v3.MetricServiceClient()

    project_name = f"projects/{PROJECT_ID}"

    now = int(time.time())

    interval = monitoring_v3.TimeInterval(
        {
            "end_time": {"seconds": now},
            "start_time": {
                "seconds": now - lookback_minutes * 60
            },
        }
    )

    metric_filter = (
        'metric.type = "kubernetes.io/container/memory/used_bytes" '
        f'AND resource.labels.namespace_name = "{namespace}"'
    )

    summaries = []

    results = client.list_time_series(
        request={
            "name": project_name,
            "filter": metric_filter,
            "interval": interval,
            "view": monitoring_v3.ListTimeSeriesRequest.TimeSeriesView.FULL,
        }
    )

    for ts in results:

        if not ts.points:
            continue

        pod = ts.resource.labels.get(
            "pod_name",
            "unknown"
        )

        container = ts.resource.labels.get(
            "container_name",
            "unknown"
        )

        latest_mb = round(
            ts.points[0].value.int64_value / (1024 * 1024),
            2
        )

        summaries.append(
            f"pod={pod} "
            f"container={container} "
            f"memory_used_mb={latest_mb}"
        )

        if len(summaries) >= 10:
            break

    return summaries


# 2. Analyze monitoring metrics using Gemini and RAG
@app.post("/analyze")
def analyze_metrics(req: MetricRequest):

    try:

        metrics = fetch_container_metrics(
            req.namespace,
            req.lookback_minutes
        )

        if not metrics:
            return {
                "agent": "monitor_agent",
                "findings": "No container memory metrics found.",
                "raw_count": 0
            }

        # Search relevant troubleshooting runbooks
        rag_query = (
            f"Kubernetes container memory usage and OOM risks "
            f"namespace={req.namespace}\n"
            + "\n".join(metrics)
        )

        runbook_context = search_runbooks(rag_query)

        system_prompt = (
            "You are a Senior GCP SRE Monitoring Agent. "
            "Analyze Kubernetes container memory usage. "
            "Identify possible memory saturation, OOM risks, "
            "unusual resource consumption and affected containers. "
            "Use the supplied runbooks for troubleshooting guidance. "
            "Do not claim an OOM event occurred unless supported by evidence. "
            "If no relevant runbook is found, explicitly state that."
        )

        user_content = (
            f"Namespace: {req.namespace}\n"
            f"Lookback: {req.lookback_minutes} minutes\n\n"
            f"Container Metrics:\n"
            f"{chr(10).join(metrics)}\n\n"
            f"Relevant Runbooks:\n{runbook_context}"
        )

        # Shared Gemini and Model Armor implementation
        analysis = generate_reasoning(
            system_prompt,
            user_content
        )

        return {
            "agent": "monitor_agent",
            "findings": analysis,
            "raw_count": len(metrics),
            "runbooks_used": True
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# 3. Health check
@app.get("/health")
def health():
    return {
        "agent": "monitor_agent",
        "status": "ok"
    }
