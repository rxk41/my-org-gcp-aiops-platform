import os
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI
from pydantic import BaseModel
from google.cloud import logging_v2
from common.llm import generate_reasoning

app = FastAPI(title="AIOps Log Agent")
PROJECT_ID = os.getenv("PROJECT_ID")


class LogRequest(BaseModel):
    namespace: str = "default"
    lookback_minutes: int = 30
    query_hint: str = ""


def fetch_recent_error_logs(namespace: str, lookback_minutes: int) -> list[str]:
    client = logging_v2.Client(project=PROJECT_ID)
    start_time = (datetime.now(timezone.utc) - timedelta(minutes=lookback_minutes)).isoformat()
    log_filter = (
        f'resource.type="k8s_container" '
        f'resource.labels.namespace_name="{namespace}" '
        f'severity>=ERROR '
        f'timestamp>="{start_time}"'
    )
    entries = []
    for entry in client.list_entries(filter_=log_filter, order_by=logging_v2.DESCENDING, max_results=25):
        payload = entry.payload if isinstance(entry.payload, str) else str(entry.payload)
        pod_name = entry.resource.labels.get("pod_name", "unknown-pod")
        entries.append(f"[{entry.timestamp.isoformat()}] pod={pod_name} msg={payload[:500]}")
    return entries


@app.post("/analyze")
def analyze_logs(req: LogRequest):
    logs = fetch_recent_error_logs(req.namespace, req.lookback_minutes)
    if not logs:
        return {"agent": "log_agent", "findings": "No ERROR logs found.", "raw_count": 0}

    system_prompt = (
        "You are a Senior GCP SRE Log Analysis Agent. Summarize error patterns, "
        "affected pods, exception types, and probable root causes."
    )
    analysis = generate_reasoning(system_prompt, f"Hint: {req.query_hint}\n\nLogs:\n" + "\n".join(logs))
    return {"agent": "log_agent", "findings": analysis, "raw_count": len(logs)}


@app.get("/health")
def health():
    return {"status": "ok"}
