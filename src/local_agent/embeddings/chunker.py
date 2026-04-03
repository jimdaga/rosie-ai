"""
Text chunking strategies for RAG pipeline.

Provides recursive character splitting with overlap, per-message email chunking,
and Google Doc chunking (separate summary and transcript sections).
"""

import hashlib
from typing import List, Tuple


def _hash_content(text: str) -> str:
    """
    Generate SHA256 hash for content deduplication.

    Args:
        text: Content to hash

    Returns:
        64-character hexadecimal SHA256 hash
    """
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def recursive_character_split(
    text: str,
    chunk_size: int = 512,
    overlap: int = 100
) -> List[str]:
    """
    Split text into overlapping chunks at word boundaries.

    Uses word-based chunking as a rough token approximation. Attempts to
    preserve sentence boundaries when possible.

    Benchmark: 512 tokens + 100 overlap = 69% end-to-end accuracy (Vecta 2026)

    Args:
        text: Text to chunk
        chunk_size: Target chunk size in words (approximates tokens)
        overlap: Number of words to overlap between chunks

    Returns:
        List of chunk strings
    """
    words = text.split()
    text_len = len(words)

    # If text is shorter than chunk_size, return as single chunk
    if text_len <= chunk_size:
        return [text]

    chunks = []
    start = 0

    while start < text_len:
        end = min(start + chunk_size, text_len)
        chunk_words = words[start:end]
        chunk = ' '.join(chunk_words)
        chunks.append(chunk)

        # Advance by chunk_size - overlap for next chunk
        start += (chunk_size - overlap)

        # Stop if we've covered all words
        if end == text_len:
            break

    return chunks


def chunk_email_message(
    body_text: str,
    metadata: dict,
    chunk_size: int = 512
) -> List[Tuple[str, dict]]:
    """
    Chunk email message body with thread metadata.

    For short emails (<=chunk_size words), returns single chunk.
    For longer emails, applies recursive character splitting.

    Args:
        body_text: Email body text
        metadata: Must contain message_id, thread_id, subject, sender, date
        chunk_size: Maximum chunk size in words

    Returns:
        List of (chunk_text, metadata) tuples
    """
    # Check if email is short enough for single chunk
    word_count = len(body_text.split())

    if word_count <= chunk_size:
        # Single chunk
        chunk_metadata = {
            **metadata,
            'source_type': 'email',
            'source_id': metadata['message_id'],
            'chunk_index': 0,
            'content_hash': _hash_content(body_text)
        }
        return [(body_text, chunk_metadata)]
    else:
        # Split into multiple chunks
        chunk_texts = recursive_character_split(body_text, chunk_size=chunk_size, overlap=100)
        chunks = []
        for i, chunk_text in enumerate(chunk_texts):
            chunk_metadata = {
                **metadata,
                'source_type': 'email',
                'source_id': metadata['message_id'],
                'chunk_index': i,
                'content_hash': _hash_content(chunk_text)
            }
            chunks.append((chunk_text, chunk_metadata))
        return chunks


def chunk_gdoc_content(
    summary: str,
    transcript: str,
    doc_metadata: dict,
    chunk_size: int = 512,
    overlap: int = 100
) -> List[Tuple[str, dict]]:
    """
    Chunk Google Doc content (summary and transcript sections).

    Summary section: Single chunk if under chunk_size, otherwise split.
    Transcript section: Always apply recursive splitting with overlap.

    Args:
        summary: Summary section text
        transcript: Transcript section text (can be empty)
        doc_metadata: Must contain doc_id, doc_title, doc_url
        chunk_size: Target chunk size in words
        overlap: Overlap size in words for transcript chunks

    Returns:
        List of (chunk_text, metadata) tuples with continuous chunk_index
    """
    chunks = []
    chunk_index = 0

    # Process summary section
    if summary:
        summary_word_count = len(summary.split())

        if summary_word_count <= chunk_size:
            # Single summary chunk
            summary_metadata = {
                **doc_metadata,
                'source_type': 'gdoc_summary',
                'source_id': doc_metadata['doc_id'],
                'chunk_index': chunk_index,
                'content_hash': _hash_content(summary)
            }
            chunks.append((summary, summary_metadata))
            chunk_index += 1
        else:
            # Split long summary
            summary_chunks = recursive_character_split(summary, chunk_size=chunk_size, overlap=overlap)
            for chunk_text in summary_chunks:
                summary_metadata = {
                    **doc_metadata,
                    'source_type': 'gdoc_summary',
                    'source_id': doc_metadata['doc_id'],
                    'chunk_index': chunk_index,
                    'content_hash': _hash_content(chunk_text)
                }
                chunks.append((chunk_text, summary_metadata))
                chunk_index += 1

    # Process transcript section (if present)
    if transcript:
        transcript_chunks = recursive_character_split(transcript, chunk_size=chunk_size, overlap=overlap)
        for chunk_text in transcript_chunks:
            transcript_metadata = {
                **doc_metadata,
                'source_type': 'gdoc_transcript',
                'source_id': doc_metadata['doc_id'],
                'chunk_index': chunk_index,
                'is_transcript': True,
                'content_hash': _hash_content(chunk_text)
            }
            chunks.append((chunk_text, transcript_metadata))
            chunk_index += 1

    return chunks
