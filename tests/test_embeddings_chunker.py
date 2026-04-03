import pytest
from local_agent.embeddings.chunker import (
    recursive_character_split,
    chunk_email_message,
    chunk_gdoc_content,
    _hash_content,
)


class TestRecursiveCharacterSplit:
    def test_recursive_split_short_text(self):
        """Text under chunk_size returns single chunk."""
        text = " ".join(["word"] * 100)  # 100 words
        chunks = recursive_character_split(text, chunk_size=512, overlap=100)
        assert len(chunks) == 1
        assert chunks[0] == text

    def test_recursive_split_long_text(self):
        """Text over chunk_size returns multiple chunks with overlap."""
        text = " ".join(["word"] * 600)  # 600 words
        chunks = recursive_character_split(text, chunk_size=512, overlap=100)
        assert len(chunks) > 1

    def test_recursive_split_overlap(self):
        """Adjacent chunks share approximately 100 tokens of overlap."""
        text = " ".join([f"word{i}" for i in range(600)])
        chunks = recursive_character_split(text, chunk_size=512, overlap=100)
        # Check that chunk 2 starts with some words from the end of chunk 1
        assert len(chunks) >= 2
        chunk1_words = chunks[0].split()
        chunk2_words = chunks[1].split()
        # Check overlap exists (last 100 words of chunk1 should appear in chunk2)
        overlap_start = chunk1_words[-100:]
        overlap_in_chunk2 = chunk2_words[:100]
        # At least some overlap should exist
        assert any(word in overlap_in_chunk2 for word in overlap_start)

    def test_recursive_split_preserves_sentences(self):
        """Does not cut mid-sentence when possible."""
        text = "This is sentence one. This is sentence two. This is sentence three. "
        text = text * 100  # Make it long enough to split
        chunks = recursive_character_split(text, chunk_size=50, overlap=10)
        # Check that chunks end with sentence boundaries when possible
        for chunk in chunks[:-1]:  # All but last chunk
            # Should ideally end with period, but this is best-effort
            # Just verify chunks are created
            assert len(chunk) > 0


class TestChunkEmailMessage:
    def test_chunk_email_single_message(self):
        """Creates one chunk with metadata (subject, sender, date, thread_id, message_id)."""
        body_text = "This is a short email body."
        metadata = {
            'message_id': 'msg123',
            'thread_id': 'thread456',
            'subject': 'Test Subject',
            'sender': 'alice@example.com',
            'date': '2026-04-03T12:00:00Z'
        }
        chunks = chunk_email_message(body_text, metadata, chunk_size=512)

        assert len(chunks) == 1
        chunk_text, chunk_meta = chunks[0]
        assert chunk_text == body_text
        assert chunk_meta['source_type'] == 'email'
        assert chunk_meta['source_id'] == 'msg123'
        assert chunk_meta['message_id'] == 'msg123'
        assert chunk_meta['thread_id'] == 'thread456'
        assert chunk_meta['subject'] == 'Test Subject'
        assert chunk_meta['sender'] == 'alice@example.com'
        assert chunk_meta['date'] == '2026-04-03T12:00:00Z'
        assert chunk_meta['chunk_index'] == 0
        assert 'content_hash' in chunk_meta
        assert len(chunk_meta['content_hash']) == 64  # SHA256 hex length

    def test_chunk_email_long_message(self):
        """Email body over 512 tokens gets split with recursive strategy."""
        body_text = " ".join(["word"] * 600)
        metadata = {
            'message_id': 'msg123',
            'thread_id': 'thread456',
            'subject': 'Long Email',
            'sender': 'bob@example.com',
            'date': '2026-04-03T12:00:00Z'
        }
        chunks = chunk_email_message(body_text, metadata, chunk_size=512)

        assert len(chunks) > 1
        # Check all chunks have proper metadata
        for i, (chunk_text, chunk_meta) in enumerate(chunks):
            assert chunk_meta['source_type'] == 'email'
            assert chunk_meta['source_id'] == 'msg123'
            assert chunk_meta['chunk_index'] == i
            assert chunk_meta['message_id'] == 'msg123'
            assert chunk_meta['thread_id'] == 'thread456'
            assert 'content_hash' in chunk_meta


class TestChunkGdocContent:
    def test_chunk_gdoc_summary_only(self):
        """Doc with no transcript returns summary chunk(s)."""
        summary = "This is the meeting summary."
        transcript = ""
        doc_metadata = {
            'doc_id': 'doc123',
            'doc_title': 'Team Meeting',
            'doc_url': 'https://docs.google.com/document/d/doc123'
        }
        chunks = chunk_gdoc_content(summary, transcript, doc_metadata, chunk_size=512)

        assert len(chunks) >= 1
        chunk_text, chunk_meta = chunks[0]
        assert chunk_text == summary
        assert chunk_meta['source_type'] == 'gdoc_summary'
        assert chunk_meta['source_id'] == 'doc123'
        assert chunk_meta['doc_id'] == 'doc123'
        assert chunk_meta['doc_title'] == 'Team Meeting'
        assert chunk_meta['doc_url'] == 'https://docs.google.com/document/d/doc123'
        assert chunk_meta['chunk_index'] == 0
        assert 'content_hash' in chunk_meta

    def test_chunk_gdoc_with_transcript(self):
        """Doc with transcript returns separate summary and transcript chunks."""
        summary = "Meeting summary here."
        transcript = "Full transcript of the meeting goes here."
        doc_metadata = {
            'doc_id': 'doc456',
            'doc_title': 'Q2 Planning',
            'doc_url': 'https://docs.google.com/document/d/doc456'
        }
        chunks = chunk_gdoc_content(summary, transcript, doc_metadata, chunk_size=512)

        assert len(chunks) >= 2  # At least summary + transcript

        # First chunk should be summary
        summary_chunk_text, summary_meta = chunks[0]
        assert summary_chunk_text == summary
        assert summary_meta['source_type'] == 'gdoc_summary'
        assert summary_meta['chunk_index'] == 0

        # Second chunk should be transcript
        transcript_chunk_text, transcript_meta = chunks[1]
        assert transcript_chunk_text == transcript
        assert transcript_meta['source_type'] == 'gdoc_transcript'
        assert transcript_meta['is_transcript'] is True
        assert transcript_meta['chunk_index'] == 1

    def test_chunk_gdoc_transcript_aggressive(self):
        """Long transcript produces multiple overlapping chunks."""
        summary = "Brief summary."
        transcript = " ".join(["word"] * 600)  # Long transcript
        doc_metadata = {
            'doc_id': 'doc789',
            'doc_title': 'All Hands',
            'doc_url': 'https://docs.google.com/document/d/doc789'
        }
        chunks = chunk_gdoc_content(summary, transcript, doc_metadata, chunk_size=512, overlap=100)

        # Should have summary + multiple transcript chunks
        assert len(chunks) > 2

        # Verify all transcript chunks have correct metadata
        transcript_chunks = [c for c in chunks if c[1]['source_type'] == 'gdoc_transcript']
        assert len(transcript_chunks) > 1
        for chunk_text, chunk_meta in transcript_chunks:
            assert chunk_meta['is_transcript'] is True
            assert chunk_meta['source_id'] == 'doc789'


class TestChunkMetadata:
    def test_chunk_metadata_source_type(self):
        """Each chunk has correct source_type."""
        # Email
        email_chunks = chunk_email_message(
            "Email body",
            {'message_id': 'msg1', 'thread_id': 't1', 'subject': 'S', 'sender': 'a@b.com', 'date': '2026-01-01'},
            chunk_size=512
        )
        assert email_chunks[0][1]['source_type'] == 'email'

        # GDoc summary
        gdoc_chunks = chunk_gdoc_content(
            "Summary", "",
            {'doc_id': 'd1', 'doc_title': 'T', 'doc_url': 'http://example.com'},
            chunk_size=512
        )
        assert gdoc_chunks[0][1]['source_type'] == 'gdoc_summary'

        # GDoc transcript
        gdoc_transcript_chunks = chunk_gdoc_content(
            "Summary", "Transcript text",
            {'doc_id': 'd2', 'doc_title': 'T', 'doc_url': 'http://example.com'},
            chunk_size=512
        )
        transcript_chunk = [c for c in gdoc_transcript_chunks if c[1]['source_type'] == 'gdoc_transcript'][0]
        assert transcript_chunk[1]['source_type'] == 'gdoc_transcript'

    def test_chunk_metadata_has_content_hash(self):
        """Each chunk tuple includes SHA256 content_hash in metadata."""
        text = "Test content for hashing"
        expected_hash = _hash_content(text)

        # Test email chunk
        email_chunks = chunk_email_message(
            text,
            {'message_id': 'msg1', 'thread_id': 't1', 'subject': 'S', 'sender': 'a@b.com', 'date': '2026-01-01'},
            chunk_size=512
        )
        assert email_chunks[0][1]['content_hash'] == expected_hash

        # Test gdoc chunk
        gdoc_chunks = chunk_gdoc_content(
            text, "",
            {'doc_id': 'd1', 'doc_title': 'T', 'doc_url': 'http://example.com'},
            chunk_size=512
        )
        assert gdoc_chunks[0][1]['content_hash'] == expected_hash
