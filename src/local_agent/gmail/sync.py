"""Gmail message sync logic - full and incremental sync."""
import structlog
import time
from datetime import datetime, timedelta
from googleapiclient.errors import HttpError

from local_agent.gmail.client import fetch_message, parse_message_payload
from local_agent.storage.models import insert_message, update_sync_state, get_sync_state

logger = structlog.get_logger()


def full_sync(service, conn, days_back=30) -> int:
    """Perform full sync of Gmail messages from last N days.

    Args:
        service: Gmail API service
        conn: SQLite connection
        days_back: Number of days to sync (default: 30)

    Returns:
        Count of messages synced
    """
    # Build query for messages after N days ago
    after_date = datetime.now() - timedelta(days=days_back)
    query = f"after:{after_date.strftime('%Y/%m/%d')}"

    logger.info("full_sync_started", days_back=days_back, query=query)

    # Paginate through all message IDs
    message_ids = []
    page_token = None

    while True:
        results = service.users().messages().list(
            userId='me',
            q=query,
            maxResults=500,
            pageToken=page_token
        ).execute()

        batch_messages = results.get('messages', [])
        message_ids.extend([msg['id'] for msg in batch_messages])

        page_token = results.get('nextPageToken')
        if not page_token:
            break

    logger.info("message_ids_fetched", count=len(message_ids))

    # Fetch and store each message
    history_id = None
    for i, message_id in enumerate(message_ids):
        message = fetch_message(service, message_id)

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

        # Log progress every 50 messages
        if (i + 1) % 50 == 0:
            logger.info("sync_progress", synced=i + 1, total=len(message_ids))

    # Update sync state
    if history_id:
        update_sync_state(conn, last_synced_at=int(time.time()), last_history_id=history_id)

    logger.info("full_sync_completed", count=len(message_ids))
    return len(message_ids)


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
        message = fetch_message(service, message_id)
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
