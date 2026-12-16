
import os
from langchain_google_community import VertexAISearchSummaryTool

PROJECT_ID = os.getenv("PROJECT_ID")
DATA_STORE_ID = os.getenv("DATA_STORE_ID", "aiops-runbook-datastore")

# Connect LangChain to Vertex AI Search
rag = VertexAISearchSummaryTool(
    project_id=PROJECT_ID,
    data_store_id=DATA_STORE_ID,
    location_id="global",
    engine_data_type=0,
    max_documents=3,
    summary_result_count=3,
    summary_include_citations=True,
)


# Search runbooks and return summary with citations
def search_runbooks(query: str) -> str:

    if not PROJECT_ID or not DATA_STORE_ID:
        return "RAG Data Store not configured."

    response = rag.invoke(query)

    return response or "No matching runbooks found."
