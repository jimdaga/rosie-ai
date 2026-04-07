"""Format calendar events for ChromaDB RAG embedding."""
import hashlib


def format_event_for_rag(event: dict) -> tuple[str, dict]:
    """Convert Calendar API event to (text, metadata) tuple for VectorStore.add_chunks().

    Text format: Title + description + attendees (for semantic search).
    Metadata includes source_type, event_id, summary, start_time, end_time, attendees, event_url, content_hash.
    """
    summary = event.get('summary', 'No title')
    description = event.get('description', '')
    start = event.get('start', {}).get('dateTime', event.get('start', {}).get('date', ''))
    end = event.get('end', {}).get('dateTime', event.get('end', {}).get('date', ''))
    attendees = event.get('attendees', [])
    attendee_emails = [a.get('email', '') for a in attendees if a.get('email')]

    # Build searchable text
    text_parts = [summary]
    if description:
        text_parts.append(description)
    if attendee_emails:
        text_parts.append(f"Attendees: {', '.join(attendee_emails)}")
    text = '\n'.join(text_parts)

    # Generate content_hash for deduplication (same as existing chunk pattern)
    content_hash = hashlib.sha256(f"calendar:{event.get('id', '')}:{text}".encode()).hexdigest()

    metadata = {
        'source_type': 'calendar_event',
        'event_id': event.get('id', ''),
        'summary': summary,
        'start_time': start,
        'end_time': end,
        'attendees': ','.join(attendee_emails),
        'event_url': event.get('htmlLink', ''),
        'content_hash': content_hash,
    }

    return (text, metadata)
