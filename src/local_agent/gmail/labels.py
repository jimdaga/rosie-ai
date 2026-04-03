"""Gmail label-based message querying."""
import structlog
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception
)
from local_agent.gmail.client import should_retry_http_error

logger = structlog.get_logger()


@retry(
    retry=retry_if_exception(should_retry_http_error),
    wait=wait_exponential(multiplier=1, min=4, max=60),
    stop=stop_after_attempt(5)
)
def fetch_gemini_notes(service, user_id='me') -> list[dict]:
    """Fetch all messages with 'Gemini' label.

    Args:
        service: Gmail API service
        user_id: User ID (default 'me')

    Returns:
        List of message dicts with 'id' and 'threadId' keys
    """
    # Get all labels
    labels_response = service.users().labels().list(userId=user_id).execute()
    labels = labels_response.get('labels', [])

    # Find Gemini label ID
    gemini_label_id = None
    for label in labels:
        if label['name'] == 'Gemini':
            gemini_label_id = label['id']
            break

    if not gemini_label_id:
        logger.warning("gemini_label_not_found", user_id=user_id)
        return []

    # Fetch messages with Gemini label (handle pagination)
    all_messages = []
    page_token = None

    while True:
        if page_token:
            response = service.users().messages().list(
                userId=user_id,
                labelIds=[gemini_label_id],
                maxResults=100,
                pageToken=page_token
            ).execute()
        else:
            response = service.users().messages().list(
                userId=user_id,
                labelIds=[gemini_label_id],
                maxResults=100
            ).execute()

        messages = response.get('messages', [])
        all_messages.extend(messages)

        page_token = response.get('nextPageToken')
        if not page_token:
            break

    logger.info("fetched_gemini_notes", count=len(all_messages))
    return all_messages
