
import os
import logging
from urllib.parse import urlparse

import google.auth
from google.auth.transport.requests import AuthorizedSession
from google.cloud import storage

logger = logging.getLogger(__name__)

PROJECT_ID = os.getenv("PROJECT_ID")
DATA_STORE_ID = os.getenv(
    "DATA_STORE_ID",
    "aiops-runbook-datastore"
)

SEARCH_URL = (
    "https://discoveryengine.googleapis.com/v1/"
    f"projects/{PROJECT_ID}/locations/global/"
    "collections/default_collection/"
    f"dataStores/{DATA_STORE_ID}/servingConfigs/default_search:search"
) if PROJECT_ID else None


def search_runbooks(query: str) -> str:
    """
    Search Vertex AI Search and retrieve matching runbook text from GCS.
    Uses the Standard edition default_search serving configuration.
    """

    if not PROJECT_ID or not DATA_STORE_ID or not SEARCH_URL:
        logger.error("RAG configuration is incomplete.")
        return ""

    try:
        credentials, _ = google.auth.default(
            scopes=["https://www.googleapis.com/auth/cloud-platform"]
        )

        session = AuthorizedSession(credentials)

        response = session.post(
            SEARCH_URL,
            json={
                "query": query,
                "pageSize": 3
            },
            timeout=30
        )
        response.raise_for_status()

        results = response.json().get("results", [])

        if not results:
            logger.info(
                "Vertex AI Search returned no matching runbooks."
            )
            return ""

        storage_client = storage.Client(
            project=PROJECT_ID,
            credentials=credentials
        )

        runbook_sections = []

        for result in results:
            document = result.get("document", {})
            metadata = document.get("derivedStructData", {})

            title = metadata.get("title", "Untitled runbook")
            gcs_uri = metadata.get("link", "")

            if not gcs_uri.startswith("gs://"):
                logger.warning(
                    "Skipping result without a GCS URI: %s",
                    title
                )
                continue

            parsed_uri = urlparse(gcs_uri)
            bucket_name = parsed_uri.netloc
            blob_name = parsed_uri.path.lstrip("/")

            if not bucket_name or not blob_name:
                logger.warning(
                    "Invalid GCS URI: %s",
                    gcs_uri
                )
                continue

            try:
                blob = (
                    storage_client
                    .bucket(bucket_name)
                    .blob(blob_name)
                )

                content = blob.download_as_text(
                    encoding="utf-8"
                )

                runbook_sections.append(
                    f"RUNBOOK: {title}\n"
                    f"SOURCE: {gcs_uri}\n"
                    f"CONTENT:\n{content[:12000]}"
                )

            except Exception:
                logger.exception(
                    "Failed to download runbook: %s",
                    gcs_uri
                )

        if not runbook_sections:
            logger.warning(
                "Search returned results, but no runbook "
                "content could be fetched."
            )
            return ""

        logger.info(
            "Successfully retrieved %d runbook(s).",
            len(runbook_sections)
        )

        return "\n\n---\n\n".join(runbook_sections)

    except Exception:
        logger.exception(
            "Vertex AI Search retrieval failed."
        )
        return ""
