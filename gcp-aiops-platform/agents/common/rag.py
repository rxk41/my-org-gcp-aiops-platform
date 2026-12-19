
import os
from langchain_google_community import VertexAISearchSummaryTool

PROJECT_ID = os.getenv("PROJECT_ID")
DATA_STORE_ID = os.getenv(
    "DATA_STORE_ID",
    "aiops-runbook-datastore"
)

# Initialize the RAG tool only when required
def get_rag_tool():

    if not PROJECT_ID or not DATA_STORE_ID:
        return None

    return VertexAISearchSummaryTool(
        name="search_runbooks",
        description=(
            "Search operational runbooks in Vertex AI Search "
            "to find troubleshooting steps and remediation guidance."
        ),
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

    rag = get_rag_tool()

    if rag is None:
        return "RAG Data Store not configured."

    try:
        response = rag.invoke(query)
        return str(response) if response else "No matching runbooks found."

    except Exception as exc:
        print(f"RAG search failed: {exc}")
        return "Unable to retrieve runbooks at this time."
