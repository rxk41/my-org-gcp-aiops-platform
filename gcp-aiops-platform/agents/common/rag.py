import os
from google.cloud import discoveryengine_v1 as discoveryengine

PROJECT_ID = os.getenv("PROJECT_ID")
DATA_STORE_ID = os.getenv("DATA_STORE_ID", "aiops-runbook-datastore")


def search_runbooks(query: str, top_k: int = 3) -> str:
    if not PROJECT_ID or not DATA_STORE_ID:
        return "RAG Data Store not configured."

    client = discoveryengine.SearchServiceClient()
    serving_config = (
        f"projects/{PROJECT_ID}/locations/global/collections/default_collection/"
        f"dataStores/{DATA_STORE_ID}/servingConfigs/default_config"
    )

    request = discoveryengine.SearchRequest(
        serving_config=serving_config,
        query=query,
        page_size=top_k,
        content_search_spec=discoveryengine.SearchRequest.ContentSearchSpec(
            snippet_spec=discoveryengine.SearchRequest.ContentSearchSpec.SnippetSpec(return_snippet=True),
            summary_spec=discoveryengine.SearchRequest.ContentSearchSpec.SummarySpec(
                summary_result_count=top_k,
                include_citations=True,
            ),
        ),
    )

    response = client.search(request)
    results = []
    if response.summary and response.summary.summary_text:
        results.append(f"Runbook Summary:\n{response.summary.summary_text}")

    for result in response.results:
        doc_data = result.document.derived_struct_data
        title = doc_data.get("title", "Runbook")
        snippets = [s.get("snippet", "") for s in doc_data.get("snippets", [])]
        results.append(f"- [{title}]: {' '.join(snippets)}")

    return "\n".join(results) if results else "No matching runbooks found."
