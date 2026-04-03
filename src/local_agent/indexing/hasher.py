"""Content hashing and deduplication filtering."""
import hashlib
import structlog

logger = structlog.get_logger()


def hash_content(content: str) -> str:
    """Generate SHA256 hash for content deduplication.

    Args:
        content: Content to hash

    Returns:
        64-character hexadecimal SHA256 hash
    """
    return hashlib.sha256(content.encode('utf-8')).hexdigest()


def filter_new_chunks(chunks: list[tuple[str, dict]], existing_hashes: set[str]) -> list[tuple[str, dict]]:
    """Filter out chunks whose content_hash already exists in the vector store.

    Args:
        chunks: List of (text, metadata) tuples. metadata must include 'content_hash'.
        existing_hashes: Set of content_hash values already in the vector store.

    Returns:
        List of new-only chunks (content_hash not in existing_hashes).
    """
    new_chunks = []

    for text, metadata in chunks:
        content_hash = metadata.get('content_hash')
        if content_hash and content_hash not in existing_hashes:
            new_chunks.append((text, metadata))

    logger.info(
        "chunks_filtered",
        total=len(chunks),
        new=len(new_chunks),
        skipped=len(chunks) - len(new_chunks)
    )

    return new_chunks
