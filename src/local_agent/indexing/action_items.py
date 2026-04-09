"""Extract action items from Google Doc text using Claude Haiku via AnthropicVertex."""
import json
import sqlite3
import structlog
from local_agent.storage.models import create_todo

logger = structlog.get_logger()

SYSTEM_PROMPT = """You extract action items from meeting notes. Return a JSON array of objects
with "title" (concise task description, 10 words max) and "priority"
("high", "medium", or "low"). Only include items assigned to or volunteered
by the user (the document owner). If no action items are found, return [].
Return ONLY valid JSON, no other text."""


def extract_action_items(doc_text: str, doc_title: str, doc_id: str, conn: sqlite3.Connection, client) -> int:
    """Extract action items from Google Doc text using Claude Haiku.

    Args:
        doc_text: Full text of the document
        doc_title: Title of the document (used as source_ref)
        doc_id: Document ID (used as source_doc_id)
        conn: SQLite database connection
        client: AnthropicVertex client instance

    Returns:
        Number of action items created (0 if any error occurs)
    """
    # Truncate doc_text to 50000 chars max
    truncated_text = doc_text[:50000]

    try:
        # Send to Claude
        response = client.messages.create(
            model="claude-haiku-4-5@20251001",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": truncated_text
                }
            ]
        )

        # Extract text from response
        response_text = response.content[0].text

        # Parse JSON response
        try:
            items = json.loads(response_text)
        except json.JSONDecodeError as e:
            logger.warning("json_parse_error", error=str(e), response=response_text)
            return 0

        # Validate that response is a list
        if not isinstance(items, list):
            logger.warning("non_list_response", type=type(items).__name__)
            return 0

        # Create todos for each item
        created_count = 0
        for item in items:
            # Validate that item has "title" key
            if not isinstance(item, dict) or "title" not in item:
                logger.warning("invalid_item", item=item)
                continue

            title = item["title"]
            priority = item.get("priority", "medium")

            # Default invalid priorities to "medium"
            if priority not in ("high", "medium", "low"):
                logger.info("invalid_priority_defaulting", priority=priority, title=title)
                priority = "medium"

            # Create the todo
            create_todo(
                conn,
                title=title,
                source='ai',
                priority=priority,
                source_ref=doc_title,
                source_doc_id=doc_id
            )
            created_count += 1

        logger.info("action_items_extracted", count=created_count, doc_id=doc_id, doc_title=doc_title)
        return created_count

    except Exception as e:
        logger.error("api_error", error=str(e), doc_id=doc_id)
        return 0
