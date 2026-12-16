
import os
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from google.cloud import logging_v2

from common.llm import generate_reasoning
from common.rag import search_runbooks

app = FastAPI(title="AIOps Log Agent")

PROJECT_ID = os.getenv("PROJECT_ID")


class LogRequest(BaseModel):
    namespace: str = Field(default="default", pattern=r"^[a-z0-9]([-a-z0-9]*[a-z0-9])?$")
    lookback_minutes: int = Field(default=30, ge=1, le=1440)
    query_hint: str = Field(default="", max_length=500)


# 1. Fetch error logs from GKE
def fetch_recent_error_logs(namespace: str, lookback_minutes: int) -> list[str]:

    if not PROJECT_ID:
        raise RuntimeError("PROJECT_ID is not configured")

    client = logging_v2.Client(project=PROJECT_ID)

    start_time = (
        datetime.now(timezone.utc) - timedelta(minutes=lookback_minutes)
    ).isoformat()

    log_filter = (
        'resource.type="k8s_container" '
        f'resource.labels.namespace_name="{namespace}" '
        'severity>=ERROR '
        f'timestamp>="{start_time}"'
    )

    entries = []

    for entry in client.list_entries(
        filter_=log_filter,
        order_by=logging_v2.DESCENDING,
        max_results=25
    ):
        payload = entry.payload if isinstance(entry.payload, str) else str(entry.payload)
        pod_name = entry.resource.labels.get("pod_name", "unknown-pod")

        entries.append(
            f"[{entry.timestamp.isoformat()}] pod={pod_name} msg={payload[:500]}"
        )

    return entries


# 2. Analyze logs using RAG and Gemini
@app.post("/analyze")
def analyze_logs(req: LogRequest):

    try:
        logs = fetch_recent_error_logs(
            req.namespace,
            req.lookback_minutes
        )

        if not logs:
            return {
                "agent": "log_agent",
                "findings": "No ERROR logs found.",
                "raw_count": 0
            }

        # Search relevant troubleshooting runbooks
        rag_query = f"{req.query_hint}\n" + "\n".join(logs[:5])
        runbook_context = search_runbooks(rag_query)

        # Prepare input for Gemini
        system_prompt = (
            "You are a Senior GCP SRE Log Analysis Agent. "
            "Analyze errors, identify affected pods, explain probable root causes, "
            "and recommend troubleshooting steps using the supplied runbooks."
        )

        user_content = (
            f"User Hint: {req.query_hint}\n\n"
            f"Error Logs:\n{chr(10).join(logs)}\n\n"
            f"Relevant Runbooks:\n{runbook_context}"
        )

        analysis = generate_reasoning(system_prompt, user_content)

        return {
            "agent": "log_agent",
            "findings": analysis,
            "raw_count": len(logs),
            "runbooks_used": True
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# 3. Health check
@app.get("/health")
def health():
    return {"status": "ok"}
