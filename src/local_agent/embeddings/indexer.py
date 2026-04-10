"""On-demand content indexer for RAG semantic search.

Indexes content from MCP tool results into ChromaDB so it becomes
searchable via search_knowledge for future queries.
"""
import hashlib
import structlog

logger = structlog.get_logger()

# Tools whose results should be indexed for RAG
INDEXABLE_TOOLS = {
    "get_gmail_message_content",
    "get_gmail_messages_content_batch",
    "get_gmail_thread_content",
    "get_doc_content",
    "get_doc_as_markdown",
}


def _hash_content(text: str) -> str:
    """Generate SHA256 hash for content deduplication."""
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def index_tool_result(vector_store, tool_name: str, result_text: str):
    """Index an MCP tool result into the vector store if it's indexable.

    Only indexes results from tools that return substantial content
    (email bodies, document text). Skips search results, metadata-only
    responses, and short content.

    Args:
        vector_store: VectorStore instance
        tool_name: Name of the MCP tool that produced this result
        result_text: The text content returned by the tool
    """
    if tool_name not in INDEXABLE_TOOLS:
        return

    if not result_text or len(result_text) < 100:
        return

    content_hash = _hash_content(result_text)

    # Check if already indexed
    existing = vector_store.get_existing_hashes()
    if content_hash in existing:
        return

    metadata = {
        'source_type': 'mcp_content',
        'source_id': content_hash,
        'tool_name': tool_name,
        'content_hash': content_hash,
    }

    vector_store.add_chunks([(result_text, metadata)])
    logger.info("on_demand_indexed", tool=tool_name, hash=content_hash[:12])
