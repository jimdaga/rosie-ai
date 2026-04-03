"""Gmail API client wrapper."""
import structlog
import base64
from email.utils import parsedate_to_datetime
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception
)

logger = structlog.get_logger()


def should_retry_http_error(exception):
    """Retry on rate limiting (429) or server errors (5xx)."""
    if isinstance(exception, HttpError):
        return exception.resp.status in [429, 500, 502, 503, 504]
    return False


def build_gmail_service(creds):
    """Build Gmail API service from credentials.

    Args:
        creds: Google OAuth2 credentials

    Returns:
        Gmail API service resource
    """
    return build('gmail', 'v1', credentials=creds)


@retry(
    retry=retry_if_exception(should_retry_http_error),
    wait=wait_exponential(multiplier=1, min=4, max=60),
    stop=stop_after_attempt(5)
)
def fetch_message(service, message_id: str) -> dict:
    """Fetch message with automatic retry on rate limiting.

    Args:
        service: Gmail API service
        message_id: Message ID to fetch

    Returns:
        Message dict in full format
    """
    return service.users().messages().get(
        userId='me',
        id=message_id,
        format='full'
    ).execute()


def parse_message_payload(message: dict) -> dict:
    """Extract metadata and body from Gmail API message payload.

    Args:
        message: Gmail API message response (full format)

    Returns:
        Dict with keys: message_id, thread_id, from_addr, to_addr, cc_addr, subject, date, body_text
    """
    payload = message['payload']
    headers = {h['name'].lower(): h['value'] for h in payload.get('headers', [])}

    # Extract body text
    body_text = ""
    if 'parts' in payload:
        # Multipart message - find text/plain part
        for part in payload['parts']:
            if part.get('mimeType') == 'text/plain':
                data = part.get('body', {}).get('data', '')
                if data:
                    body_text = base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
                break
    elif payload.get('body', {}).get('data'):
        # Simple message without parts
        data = payload['body']['data']
        body_text = base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')

    # Parse date to Unix timestamp
    date_str = headers.get('date', '')
    date_timestamp = None
    if date_str:
        try:
            dt = parsedate_to_datetime(date_str)
            date_timestamp = int(dt.timestamp())
        except Exception:
            pass

    return {
        'message_id': message['id'],
        'thread_id': message['threadId'],
        'from_addr': headers.get('from', ''),
        'to_addr': headers.get('to', ''),
        'cc_addr': headers.get('cc', ''),
        'subject': headers.get('subject', ''),
        'date': date_timestamp,
        'body_text': body_text
    }
