import os
import httpx
import google.auth.transport.requests
import google.oauth2.id_token
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from common.llm import sanitize_prompt_with_model_armor, generate_reasoning
from common.rag import search_runbooks

app = FastAPI(title="AIOps Orchestrator Agent")
LOG_AGENT_URL = os.getenv("LOG_AGENT_URL", "")
MONITOR_AGENT_URL = os.getenv("MONITOR_AGENT_URL", "")


class IncidentRequest(BaseModel):
    incident_query: str
    namespace: str = "default"
    lookback_minutes: int = 30


def call_internal_agent(url: str, payload: dict) -> dict:
    if not url:
        return {"findings": "Agent URL not configured."}
    auth_req = google.auth.transport.requests.Request()
    token = google.oauth2.id_token.fetch_id_token(auth_req, url)
    headers = {"Authorization": f"Bearer {token}"}
    with httpx.Client(timeout=30.0) as client:
        resp = client.post(f"{url}/analyze", json=payload, headers=headers)
        resp.raise_for_status()
        return resp.json()


@app.post("/investigate")
def investigate(req: IncidentRequest):
    is_safe, clean_query = sanitize_prompt_with_model_armor(req.incident_query)
    if not is_safe:
        raise HTTPException(status_code=400, detail=clean_query)

    log_data = call_internal_agent(
        LOG_AGENT_URL,
        {"namespace": req.namespace, "lookback_minutes": req.lookback_minutes, "query_hint": clean_query},
    )
    metric_data = call_internal_agent(
        MONITOR_AGENT_URL,
        {"namespace": req.namespace, "lookback_minutes": req.lookback_minutes},
    )
    runbook_context = search_runbooks(clean_query)

    system_prompt = (
        "You are the Lead AIOps Incident Orchestrator. Correlate log findings, "
        "metric findings, and internal SOP runbooks to deliver a clear Root Cause Analysis (RCA) "
        "and step-by-step kubectl/GCP remediation commands." \
        "If issue received outside runbooks say not found"
    )
    combined_context = (
        f"Incident: {clean_query}\n"
        f"Namespace: {req.namespace}\n\n"
        f"--- Log Agent Findings ---\n{log_data.get('findings')}\n\n"
        f"--- Monitoring Agent Findings ---\n{metric_data.get('findings')}\n\n"
        f"--- Matching SOP Runbooks (RAG) ---\n{runbook_context}"
    )
    rca = generate_reasoning(system_prompt, combined_context)
    return {
        "incident": clean_query,
        "namespace": req.namespace,
        "rca_and_remediation": rca,
        "sources": {"logs": log_data, "metrics": metric_data},
    }


@app.get("/health")
def health():
    return {"status": "ok"}
