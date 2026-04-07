"""Incremental calendar sync with syncToken for RAG embedding."""
import structlog
from googleapiclient.errors import HttpError
from local_agent.calendar.formatter import format_event_for_rag

logger = structlog.get_logger()


def sync_calendar_events(service, vector_store, conn):
    """Sync calendar events into ChromaDB for RAG search.

    Uses syncToken for incremental sync (only changed events since last sync).
    On first run or 410 error, performs full sync.
    Stores syncToken in SQLite calendar_sync table.

    Args:
        service: Google Calendar API service object
        vector_store: VectorStore instance
        conn: SQLite connection (for sync token storage)

    Returns:
        int: Number of event chunks added/updated
    """
    # Ensure sync state table exists
    conn.execute("""
        CREATE TABLE IF NOT EXISTS calendar_sync (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)
    conn.commit()

    # Load stored sync token
    row = conn.execute("SELECT value FROM calendar_sync WHERE key = 'sync_token'").fetchone()
    stored_token = row[0] if row else None

    events, new_token = _fetch_events_incremental(service, stored_token)

    if new_token:
        conn.execute(
            "INSERT OR REPLACE INTO calendar_sync (key, value) VALUES ('sync_token', ?)",
            (new_token,)
        )
        conn.commit()

    # Format events for RAG and add to vector store
    chunks = []
    for event in events:
        # Skip cancelled events
        if event.get('status') == 'cancelled':
            continue
        chunks.append(format_event_for_rag(event))

    if chunks:
        vector_store.add_chunks(chunks)

    logger.info("calendar_sync_complete", events_synced=len(chunks), had_token=stored_token is not None)
    return len(chunks)


def _fetch_events_incremental(service, sync_token=None):
    """Fetch events using incremental sync pattern.

    Returns (events_list, new_sync_token).
    On 410 error, clears token and retries with full sync.
    """
    params = {'calendarId': 'primary', 'maxResults': 2500}
    if sync_token:
        params['syncToken'] = sync_token
    else:
        # Full sync - expand recurring events
        params['singleEvents'] = True

    all_events = []

    while True:
        try:
            response = service.events().list(**params).execute()
        except HttpError as e:
            if e.resp.status == 410:
                logger.warning("calendar_sync_token_invalid_full_resync")
                return _fetch_events_incremental(service, sync_token=None)
            raise

        all_events.extend(response.get('items', []))

        page_token = response.get('nextPageToken')
        if page_token:
            params['pageToken'] = page_token
        else:
            return all_events, response.get('nextSyncToken')
