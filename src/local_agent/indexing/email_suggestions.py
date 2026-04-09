"""Extract task suggestions from email bodies using Claude Haiku via AnthropicVertex."""
import json
import sqlite3
import threading
import structlog
from local_agent.storage.models import create_suggestion, is_duplicate_suggestion

logger = structlog.get_logger()

EXTRACTION_TIMEOUT = 30  # seconds per email (user locked decision)

SYSTEM_PROMPT_EMAIL = """You extract action items from emails. Return a JSON array of objects
with "title" (concise task description, 10 words max), "priority" ("high", "medium", or "low"),
"confidence" (float 0.0-1.0 indicating certainty this is an actionable task),
and "excerpt" (the 1-2 sentence quote from the email that contains the action item, max 200 chars).
Only include items explicitly assigned to or requested from the recipient.
Use HIGH confidence (0.8+) for direct assignments like "Jim, can you review the PR?"
Use MEDIUM confidence (0.5-0.8) for implied tasks like "It would be great if someone could..."
If no action items found, return [].
Return ONLY valid JSON, no other text."""


def extract_email_suggestions(
    email_body: str,
    subject: str,
    message_id: str,
    conn: sqlite3.Connection,
    client,
) -> int:
    """Extract task suggestions from an email body using Claude Haiku.

    Args:
        email_body: Plain text body of the email
        subject: Email subject line (used as source_ref)
        message_id: Gmail message ID (used as source_doc_id)
        conn: SQLite database connection
        client: AnthropicVertex client instance

    Returns:
        Number of suggestions created (0 if error or timeout)
    """
    # Truncate to 10000 chars (emails shorter than docs)
    truncated = email_body[:10000]

    # Use threading.Timer for timeout enforcement
    result = {"count": 0, "error": None}

    def _do_extraction():
        try:
            response = client.messages.create(
                model="claude-haiku-4-5@20251001",
                max_tokens=1024,
                system=SYSTEM_PROMPT_EMAIL,
                messages=[{"role": "user", "content": truncated}]
            )

            response_text = response.content[0].text

            try:
                items = json.loads(response_text)
            except json.JSONDecodeError as e:
                logger.warning("email_suggestion_json_error", error=str(e), message_id=message_id)
                return

            if not isinstance(items, list):
                logger.warning("email_suggestion_non_list", type=type(items).__name__, message_id=message_id)
                return

            # Filter by high confidence threshold (0.8+) per user locked decision
            high_conf = [item for item in items if isinstance(item, dict)
                        and "title" in item
                        and item.get("confidence", 0) >= 0.8]

            created = 0
            for item in high_conf:
                title = item["title"]
                priority = item.get("priority", "medium")
                if priority not in ("high", "medium", "low"):
                    priority = "medium"

                # Deduplication check (against todos AND existing suggestions)
                if is_duplicate_suggestion(conn, title):
                    logger.info("email_suggestion_duplicate_skipped", title=title, message_id=message_id)
                    continue

                excerpt = item.get("excerpt", "")[:200]  # Max 200 chars
                confidence = item.get("confidence", 0.8)

                create_suggestion(
                    conn,
                    title=title,
                    priority=priority,
                    source="email",
                    source_ref=subject,
                    source_doc_id=message_id,
                    excerpt=excerpt,
                    confidence=confidence,
                )
                created += 1

            result["count"] = created
            logger.info("email_suggestions_extracted", count=created, message_id=message_id, subject=subject)

        except Exception as e:
            result["error"] = str(e)
            logger.error("email_suggestion_api_error", error=str(e), message_id=message_id)

    # Run extraction with timeout
    thread = threading.Thread(target=_do_extraction)
    thread.start()
    thread.join(timeout=EXTRACTION_TIMEOUT)

    if thread.is_alive():
        logger.warning("email_suggestion_timeout", message_id=message_id, timeout=EXTRACTION_TIMEOUT)
        return 0

    return result["count"]
