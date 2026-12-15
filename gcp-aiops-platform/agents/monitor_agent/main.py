import os
import time
from fastapi import FastAPI
from pydantic import BaseModel
from google.cloud import monitoring_v3
from common.llm import generate_reasoning

app = FastAPI(title="AIOps Monitoring Agent")
PROJECT_ID = os.getenv("PROJECT_ID")


class MetricRequest(BaseModel):
    namespace: str = "default"
    lookback_minutes: int = 30


def fetch_container_metrics(namespace: str, lookback_minutes: int) -> list[str]:
    client = monitoring_v3.MetricServiceClient()
    project_name = f"projects/{PROJECT_ID}"
    now = time.time()
    interval = monitoring_v3.TimeInterval(
        {
            "end_time": {"seconds": int(now)},
            "start_time": {"seconds": int(now - lookback_minutes * 60)},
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
    for ts in list(results)[:10]:
        pod = ts.resource.labels.get("pod_name", "unknown")
        container = ts.resource.labels.get("container_name", "unknown")
        latest_mb = round(ts.points[0].value.int64_value / (1024 * 1024), 2) if ts.points else 0
        summaries.append(f"pod={pod} container={container} memory_used_mb={latest_mb}")
    return summaries


@app.post("/analyze")
def analyze_metrics(req: MetricRequest):
    metrics = fetch_container_metrics(req.namespace, req.lookback_minutes)
    if not metrics:
        return {"agent": "monitor_agent", "findings": "No container metric anomalies found."}

    system_prompt = (
        "You are a Senior GCP SRE Monitoring Agent. Analyze container memory usage "
        "and highlight OOM risks or resource saturation."
    )
    analysis = generate_reasoning(system_prompt, "\n".join(metrics))
    return {"agent": "monitor_agent", "findings": analysis}


@app.get("/health")
def health():
    return {"status": "ok"}
