"""Google Docs API client with retry logic."""
import re
import structlog
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception
)
from local_agent.gmail.client import should_retry_http_error

logger = structlog.get_logger()


def build_docs_service(creds):
    """Build Google Docs API service from credentials.

    Args:
        creds: Google OAuth2 credentials

    Returns:
        Google Docs API service resource
    """
    return build('docs', 'v1', credentials=creds)


def extract_doc_id_from_url(url: str) -> str | None:
    """Extract document ID from Google Docs URL.

    Args:
        url: Google Docs URL (e.g., https://docs.google.com/document/d/abc123/edit)

    Returns:
        Document ID or None if URL doesn't match pattern
    """
    pattern = r'docs\.google\.com/document/d/([a-zA-Z0-9_-]+)'
    match = re.search(pattern, url)
    if match:
        return match.group(1)
    return None


@retry(
    retry=retry_if_exception(should_retry_http_error),
    wait=wait_exponential(multiplier=1, min=4, max=60),
    stop=stop_after_attempt(5)
)
def fetch_document(service, doc_id: str) -> dict | None:
    """Fetch Google Doc with retry logic.

    Args:
        service: Google Docs API service
        doc_id: Document ID

    Returns:
        Document dict or None if permission error (403) or not found (404)
    """
    try:
        return service.documents().get(
            documentId=doc_id,
            includeTabsContent=True,
        ).execute()
    except HttpError as e:
        if e.resp.status == 403:
            error_body = e.content.decode() if e.content else ""
            if "SERVICE_DISABLED" in error_body or "has not been used in project" in error_body:
                logger.error(
                    "gdocs_api_disabled",
                    message="Google Docs API is not enabled. Enable it at: "
                    "https://console.cloud.google.com/apis/api/docs.googleapis.com"
                )
            else:
                logger.warning("gdocs_permission_denied", doc_id=doc_id)
            return None
        elif e.resp.status == 404:
            logger.warning("gdocs_not_found", doc_id=doc_id)
            return None
        else:
            raise
