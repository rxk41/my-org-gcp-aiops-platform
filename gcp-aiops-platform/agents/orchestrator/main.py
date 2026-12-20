
import os
import httpx

import google.auth.transport.requests
import google.oauth2.id_token

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from common.llm import sanitize_prompt, generate_reasoning
from common.rag import search_runbooks


app = FastAPI(title="AIOps Orchestrator Agent")

LOG_AGENT_URL = os.getenv("LOG_AGENT_URL", "").rstrip("/")
MONITOR_AGENT_URL = os.getenv("MONITOR_AGENT_URL", "").rstrip("/")


class IncidentRequest(BaseModel):
    incident_query: str = Field(min_length=1, max_length=2000)
    namespace: str = Field(default="default")
    lookback_minutes: int = Field(default=30, ge=1, le=1440)


# 1. Invoke internal Cloud Run agents using IAM authentication
def call_internal_agent(url: str, payload: dict) -> dict:

    if not url:
        raise RuntimeError("Internal agent URL is not configured")

    auth_req = google.auth.transport.requests.Request()

    token = google.oauth2.id_token.fetch_id_token(
        auth_req,
        url
    )

    headers = {
        "Authorization": f"Bearer {token}"
    }

    with httpx.Client(timeout=60.0) as client:

        response = client.post(
            f"{url}/analyze",
            json=payload,
            headers=headers
        )

        response.raise_for_status()

        return response.json()


# 2. Investigate incident using Log Agent, Monitor Agent and RAG
@app.post("/investigate")
def investigate(req: IncidentRequest):

    try:

        # Sanitize incident prompt using Model Armor
        is_safe, clean_query = sanitize_prompt(req.incident_query)

        if not is_safe:
            raise HTTPException(
                status_code=400,
                detail="Incident query rejected by Model Armor."
            )

        # Invoke Log Agent
        log_data = call_internal_agent(
            LOG_AGENT_URL,
            {
                "namespace": req.namespace,
                "lookback_minutes": req.lookback_minutes,
                "query_hint": clean_query
            }
        )

        # Invoke Monitoring Agent
        metric_data = call_internal_agent(
            MONITOR_AGENT_URL,
            {
                "namespace": req.namespace,
                "lookback_minutes": req.lookback_minutes
            }
        )

        # Retrieve relevant troubleshooting runbooks
        runbook_context = search_runbooks(clean_query)

        # Prepare RCA system instructions
        system_prompt = (
            "You are the Lead AIOps Incident Orchestrator. "
            "Correlate log findings, monitoring findings, and internal SOP runbooks. "
            "Provide a clear Root Cause Analysis (RCA), probable causes, "
            "impact assessment, and step-by-step kubectl/GCP remediation commands. "
            "Use supplied runbooks as the authoritative troubleshooting reference. "
            "If no relevant runbook is found, explicitly state that no matching "
            "runbook was found. Do not invent runbook procedures."
        )

        combined_context = (
            f"Incident: {clean_query}\n"
            f"Namespace: {req.namespace}\n\n"

            f"--- Log Agent Findings ---\n"
            f"{log_data.get('findings', 'No log findings available.')}\n\n"

            f"--- Monitoring Agent Findings ---\n"
            f"{metric_data.get('findings', 'No metric findings available.')}\n\n"

            f"--- Matching SOP Runbooks (RAG) ---\n"
            f"{runbook_context}"
        )

        # Generate final RCA using Gemini and shared Model Armor protection
        rca = generate_reasoning(
            system_prompt,
            combined_context
        )

        return {
            "agent": "aiops_orchestrator",
            "incident": clean_query,
            "namespace": req.namespace,
            "rca_and_remediation": rca,
            "sources": {
                "logs": log_data,
                "metrics": metric_data
            }
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# 3. Health check
@app.get("/health")
def health():
    return {
        "agent": "aiops_orchestrator",
        "status": "ok"
    }
