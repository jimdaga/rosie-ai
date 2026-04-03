"""Tests for content hashing and chunk filtering."""
import pytest
from local_agent.indexing.hasher import hash_content, filter_new_chunks


def test_hash_content():
    """SHA256 hash of 'hello' equals known hash value."""
    result = hash_content("hello")
    expected = "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"
    assert result == expected


def test_hash_content_deterministic():
    """Same input always produces same hash."""
    text = "This is a test message for hashing"
    hash1 = hash_content(text)
    hash2 = hash_content(text)
    assert hash1 == hash2
    assert len(hash1) == 64  # SHA256 produces 64-character hex string


def test_filter_new_chunks_all_new():
    """Returns all chunks when existing_hashes is empty."""
    chunks = [
        ("chunk1", {"content_hash": "hash1"}),
        ("chunk2", {"content_hash": "hash2"}),
        ("chunk3", {"content_hash": "hash3"})
    ]
    existing_hashes = set()

    result = filter_new_chunks(chunks, existing_hashes)

    assert len(result) == 3
    assert result == chunks


def test_filter_new_chunks_some_existing():
    """Filters out chunks whose content_hash exists."""
    chunks = [
        ("chunk1", {"content_hash": "hash1"}),
        ("chunk2", {"content_hash": "hash2"}),
        ("chunk3", {"content_hash": "hash3"}),
        ("chunk4", {"content_hash": "hash4"})
    ]
    existing_hashes = {"hash2", "hash4"}

    result = filter_new_chunks(chunks, existing_hashes)

    assert len(result) == 2
    assert result[0] == ("chunk1", {"content_hash": "hash1"})
    assert result[1] == ("chunk3", {"content_hash": "hash3"})


def test_filter_new_chunks_all_existing():
    """Returns empty list when all hashes exist."""
    chunks = [
        ("chunk1", {"content_hash": "hash1"}),
        ("chunk2", {"content_hash": "hash2"})
    ]
    existing_hashes = {"hash1", "hash2", "hash3"}

    result = filter_new_chunks(chunks, existing_hashes)

    assert len(result) == 0
    assert result == []
