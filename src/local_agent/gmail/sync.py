"""Gmail message sync logic - full and incremental sync."""
import ssl
import structlog
import time
from datetime import datetime, timedelta
from googleapiclient.errors import HttpError
from requests.exceptions import ConnectionError as RequestsConnectionError

from local_agent.gmail.client import fetch_message, parse_message_payload
from local_agent.storage.models import insert_message, message_exists, update_sync_state, get_sync_state

logger = structlog.get_logger()

_TRANSIENT_ERRORS = (ssl.SSLError, RequestsConnectionError, OSError)


def _fetch_with_retry(service, message_id, retries=2):
    """Fetch a message with retry on transient network errors."""
    for attempt in range(retries + 1):
        try:
            return fetch_message(service, message_id)
        except _TRANSIENT_ERRORS as e:
            if attempt < retries:
                logger.warning("transient_error_retry", message_id=message_id, attempt=attempt + 1, error=str(e))
                time.sleep(1)
            else:
                raise


class RateLimitError(Exception):
    """Raised when Gmail API returns 429 with a Retry-After time."""
    def __init__(self, retry_after_seconds: int):
        self.retry_after_seconds = retry_after_seconds
        retry_at = datetime.now() + timedelta(seconds=retry_after_seconds)
        super().__init__(f"Gmail rate limited. Try again after {retry_at.strftime('%I:%M %p')}")


def _check_api_disabled(error: HttpError):
    """Log a clear error if the API is disabled on the GCP project."""
    if error.resp.status == 403:
        error_body = error.content.decode() if error.content else ""
        if "SERVICE_DISABLED" in error_body or "has not been used in project" in error_body:
            logger.error(
                "gmail_api_disabled",
                message="Gmail API is not enabled. Enable it at: "
                "https://console.cloud.google.com/apis/api/gmail.googleapis.com"
            )
            raise RuntimeError(
                "Gmail API is not enabled on your GCP project. "
                "Enable it at: https://console.cloud.google.com/apis/api/gmail.googleapis.com"
            )


def _check_rate_limit(error: HttpError):
    """Raise RateLimitError if this is a 429 with retry info."""
    if error.resp.status == 429:
        # Parse retry-after from error details if available
        import re
        match = re.search(r'Retry after (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})', str(error))
        if match:
            retry_time = datetime.fromisoformat(match.group(1))
            wait_seconds = max(int((retry_time - datetime.now()).total_seconds()), 60)
            raise RateLimitError(wait_seconds)
        raise RateLimitError(3600)  # Default 1 hour if can't parse


def full_sync(service, conn, days_back=30) -> int:
    """Perform full sync of Gmail messages from last N days.
    Skips messages already in the database to minimize API calls.

    Args:
        service: Gmail API service
        conn: SQLite connection
        days_back: Number of days to sync (default: 30)

    Returns:
        Count of NEW messages synced (not already in DB)
    """
    after_date = datetime.now() - timedelta(days=days_back)
    query = f"after:{after_date.strftime('%Y/%m/%d')}"

    logger.info("full_sync_started", days_back=days_back, query=query)

    # Paginate through all message IDs
    message_ids = []
    page_token = None

    while True:
        try:
            results = service.users().messages().list(
                userId='me',
                q=query,
                maxResults=500,
                pageToken=page_token
            ).execute()
        except HttpError as e:
            _check_api_disabled(e)
            _check_rate_limit(e)
            raise

        batch_messages = results.get('messages', [])
        message_ids.extend([msg['id'] for msg in batch_messages])

        page_token = results.get('nextPageToken')
        if not page_token:
            break

    logger.info("message_ids_fetched", count=len(message_ids))

    # Filter out messages we already have
    new_ids = [mid for mid in message_ids if not message_exists(conn, mid)]
    logger.info("new_messages_to_fetch", total=len(message_ids), new=len(new_ids), skipped=len(message_ids) - len(new_ids))

    # Fetch and store only new messages
    history_id = None
    skipped = 0
    for i, message_id in enumerate(new_ids):
        try:
            message = _fetch_with_retry(service, message_id)
        except HttpError as e:
            _check_api_disabled(e)
            _check_rate_limit(e)
            if e.resp.status == 404:
                logger.warning("message_not_found", message_id=message_id)
                skipped += 1
                continue
            raise

        # Track historyId from first (most recent) message
        if i == 0:
            history_id = message.get('historyId')

        parsed = parse_message_payload(message)
        insert_message(
            conn,
            message_id=parsed['message_id'],
            thread_id=parsed['thread_id'],
            from_addr=parsed['from_addr'],
            to_addr=parsed['to_addr'],
            cc_addr=parsed['cc_addr'],
            subject=parsed['subject'],
            date=parsed['date'],
            body_text=parsed['body_text']
        )

        if (i + 1) % 50 == 0:
            logger.info("sync_progress", synced=i + 1, total=len(new_ids))

    # If no new messages, still grab historyId from the list for future incremental syncs
    if not history_id and message_ids:
        try:
            first_msg = _fetch_with_retry(service, message_ids[0])
            history_id = first_msg.get('historyId')
        except HttpError as e:
            _check_api_disabled(e)
            _check_rate_limit(e)
            if e.resp.status != 404:
                raise
            logger.warning("message_not_found_for_history", message_id=message_ids[0])

    if history_id:
        update_sync_state(conn, last_synced_at=int(time.time()), last_history_id=history_id)

    logger.info("full_sync_completed", new_count=len(new_ids), total_listed=len(message_ids))
    return len(new_ids)


def incremental_sync(service, conn, start_history_id: str) -> int:
    """Perform incremental sync using historyId.

    Args:
        service: Gmail API service
        conn: SQLite connection
        start_history_id: Starting historyId from last sync

    Returns:
        Count of new messages synced, or -1 if historyId expired (caller should do full_sync)
    """
    logger.info("incremental_sync_started", start_history_id=start_history_id)

    try:
        results = service.users().history().list(
            userId='me',
            startHistoryId=start_history_id,
            historyTypes=['messageAdded']
        ).execute()
    except HttpError as error:
        _check_api_disabled(error)
        _check_rate_limit(error)
        if error.resp.status == 404:
            logger.warning("history_id_expired", start_history_id=start_history_id)
            return -1  # Signal caller to do full_sync
        raise

    # Extract new message IDs from history
    history = results.get('history', [])
    new_message_ids = []
    for change in history:
        for msg in change.get('messagesAdded', []):
            new_message_ids.append(msg['message']['id'])

    logger.info("new_messages_found", count=len(new_message_ids))

    # Fetch and store new messages
    latest_history_id = results.get('historyId', start_history_id)
    for message_id in new_message_ids:
        try:
            message = _fetch_with_retry(service, message_id)
        except HttpError as e:
            _check_api_disabled(e)
            _check_rate_limit(e)
            if e.resp.status == 404:
                logger.warning("message_not_found", message_id=message_id)
                continue
            raise
        parsed = parse_message_payload(message)
        insert_message(
            conn,
            message_id=parsed['message_id'],
            thread_id=parsed['thread_id'],
            from_addr=parsed['from_addr'],
            to_addr=parsed['to_addr'],
            cc_addr=parsed['cc_addr'],
            subject=parsed['subject'],
            date=parsed['date'],
            body_text=parsed['body_text']
        )

    # Update sync state with new historyId
    update_sync_state(conn, last_synced_at=int(time.time()), last_history_id=latest_history_id)

    logger.info("incremental_sync_completed", count=len(new_message_ids))
    return len(new_message_ids)


def sync_messages(service, conn, days_back=30) -> int:
    """Sync Gmail messages - incremental if possible, full sync otherwise.

    Args:
        service: Gmail API service
        conn: SQLite connection
        days_back: Number of days to sync for full sync (default: 30)

    Returns:
        Count of messages synced
    """
    sync_state = get_sync_state(conn)
    last_history_id = sync_state.get('last_history_id')

    if last_history_id:
        # Try incremental sync
        count = incremental_sync(service, conn, last_history_id)
        if count == -1:
            # historyId expired, fall back to full sync
            logger.info("fallback_to_full_sync")
            count = full_sync(service, conn, days_back=days_back)
    else:
        # No history_id, do full sync
        count = full_sync(service, conn, days_back=days_back)

    return count
