"""Tests for indexing orchestrator."""
import pytest
from unittest.mock import MagicMock, patch, call


def test_index_emails_processes_all_messages():
    """Indexes all messages from SQLite, produces chunks."""
    from local_agent.indexing.orchestrator import index_emails

    # Mock database messages
    mock_messages = [
        {
            'message_id': 'msg1',
            'thread_id': 'thread1',
            'subject': 'Test Email 1',
            'from_addr': 'alice@example.com',
            'date': 1234567890,
            'body_text': 'This is the first test email body.'
        },
        {
            'message_id': 'msg2',
            'thread_id': 'thread2',
            'subject': 'Test Email 2',
            'from_addr': 'bob@example.com',
            'date': 1234567900,
            'body_text': 'This is the second test email body.'
        }
    ]

    # Mock dependencies
    mock_conn = MagicMock()
    mock_vector_store = MagicMock()
    mock_vector_store.get_existing_hashes.return_value = set()
    mock_vector_store.add_chunks.return_value = 2

    with patch('local_agent.indexing.orchestrator.get_all_messages', return_value=mock_messages), \
         patch('local_agent.indexing.orchestrator.chunk_email_message') as mock_chunk, \
         patch('local_agent.indexing.orchestrator.filter_new_chunks') as mock_filter:

        # Setup chunk_email_message to return one chunk per message
        mock_chunk.side_effect = [
            [("chunk1", {"content_hash": "hash1"})],
            [("chunk2", {"content_hash": "hash2"})]
        ]

        # filter_new_chunks returns all chunks (all new)
        mock_filter.return_value = [
            ("chunk1", {"content_hash": "hash1"}),
            ("chunk2", {"content_hash": "hash2"})
        ]

        result = index_emails(mock_conn, mock_vector_store)

        # Verify get_all_messages was called
        assert result == 2
        mock_vector_store.add_chunks.assert_called_once()
        # Verify chunk_email_message called for each message
        assert mock_chunk.call_count == 2


def test_index_emails_skips_already_indexed():
    """Skips messages whose chunks are already in vectorstore."""
    from local_agent.indexing.orchestrator import index_emails

    mock_messages = [
        {
            'message_id': 'msg1',
            'thread_id': 'thread1',
            'subject': 'Test Email 1',
            'from_addr': 'alice@example.com',
            'date': 1234567890,
            'body_text': 'This is test body.'
        }
    ]

    mock_conn = MagicMock()
    mock_vector_store = MagicMock()
    # Existing hash matches the chunk that will be produced
    mock_vector_store.get_existing_hashes.return_value = {"hash1"}
    mock_vector_store.add_chunks.return_value = 0

    with patch('local_agent.indexing.orchestrator.get_all_messages', return_value=mock_messages), \
         patch('local_agent.indexing.orchestrator.chunk_email_message') as mock_chunk, \
         patch('local_agent.indexing.orchestrator.filter_new_chunks') as mock_filter:

        mock_chunk.return_value = [("chunk1", {"content_hash": "hash1"})]
        # filter_new_chunks returns empty (all existing)
        mock_filter.return_value = []

        result = index_emails(mock_conn, mock_vector_store)

        assert result == 0
        mock_vector_store.add_chunks.assert_called_once_with([])


def test_index_gemini_docs_fetches_and_indexes():
    """Fetches Gemini notes, extracts Doc links, fetches docs, chunks and indexes."""
    from local_agent.indexing.orchestrator import index_gemini_docs

    mock_gmail_service = MagicMock()
    mock_docs_service = MagicMock()
    mock_vector_store = MagicMock()
    mock_vector_store.get_existing_hashes.return_value = set()
    mock_vector_store.add_chunks.return_value = 2

    with patch('local_agent.indexing.orchestrator.fetch_gemini_notes') as mock_fetch_notes, \
         patch('local_agent.indexing.orchestrator.fetch_message') as mock_fetch_msg, \
         patch('local_agent.indexing.orchestrator.extract_html_body') as mock_extract_html, \
         patch('local_agent.indexing.orchestrator.extract_gdocs_links') as mock_extract_links, \
         patch('local_agent.indexing.orchestrator.extract_doc_id_from_url') as mock_extract_id, \
         patch('local_agent.indexing.orchestrator.fetch_document') as mock_fetch_doc, \
         patch('local_agent.indexing.orchestrator.extract_text_from_doc') as mock_extract_text, \
         patch('local_agent.indexing.orchestrator.split_summary_transcript') as mock_split, \
         patch('local_agent.indexing.orchestrator.chunk_gdoc_content') as mock_chunk_gdoc, \
         patch('local_agent.indexing.orchestrator.filter_new_chunks') as mock_filter:

        # Setup mocks
        mock_fetch_notes.return_value = [{'id': 'gemini1', 'threadId': 'thread1'}]
        mock_fetch_msg.return_value = {'id': 'gemini1'}
        mock_extract_html.return_value = '<a href="https://docs.google.com/document/d/abc123">Doc</a>'
        mock_extract_links.return_value = ['https://docs.google.com/document/d/abc123']
        mock_extract_id.return_value = 'abc123'
        mock_fetch_doc.return_value = {'title': 'Meeting Notes', 'documentId': 'abc123'}
        mock_extract_text.return_value = 'Summary\nTranscript\nDetails here'
        mock_split.return_value = ('Summary', 'Transcript\nDetails here')
        mock_chunk_gdoc.return_value = [
            ("chunk1", {"content_hash": "hash1"}),
            ("chunk2", {"content_hash": "hash2"})
        ]
        mock_filter.return_value = [
            ("chunk1", {"content_hash": "hash1"}),
            ("chunk2", {"content_hash": "hash2"})
        ]

        result = index_gemini_docs(mock_gmail_service, mock_docs_service, mock_vector_store)

        assert result == 2
        mock_vector_store.add_chunks.assert_called_once()
        mock_chunk_gdoc.assert_called_once()


def test_index_gemini_docs_logs_permission_error():
    """Logs but continues when a Doc returns None (403/404)."""
    from local_agent.indexing.orchestrator import index_gemini_docs

    mock_gmail_service = MagicMock()
    mock_docs_service = MagicMock()
    mock_vector_store = MagicMock()
    mock_vector_store.get_existing_hashes.return_value = set()
    mock_vector_store.add_chunks.return_value = 0

    with patch('local_agent.indexing.orchestrator.fetch_gemini_notes') as mock_fetch_notes, \
         patch('local_agent.indexing.orchestrator.fetch_message') as mock_fetch_msg, \
         patch('local_agent.indexing.orchestrator.extract_html_body') as mock_extract_html, \
         patch('local_agent.indexing.orchestrator.extract_gdocs_links') as mock_extract_links, \
         patch('local_agent.indexing.orchestrator.extract_doc_id_from_url') as mock_extract_id, \
         patch('local_agent.indexing.orchestrator.fetch_document') as mock_fetch_doc, \
         patch('local_agent.indexing.orchestrator.filter_new_chunks') as mock_filter:

        mock_fetch_notes.return_value = [{'id': 'gemini1', 'threadId': 'thread1'}]
        mock_fetch_msg.return_value = {'id': 'gemini1'}
        mock_extract_html.return_value = '<a href="https://docs.google.com/document/d/abc123">Doc</a>'
        mock_extract_links.return_value = ['https://docs.google.com/document/d/abc123']
        mock_extract_id.return_value = 'abc123'
        # fetch_document returns None (permission denied)
        mock_fetch_doc.return_value = None
        mock_filter.return_value = []

        result = index_gemini_docs(mock_gmail_service, mock_docs_service, mock_vector_store)

        # Should complete without error, no chunks added
        assert result == 0
        mock_vector_store.add_chunks.assert_called_once_with([])


def test_run_indexing_calls_both():
    """run_indexing calls index_emails and index_gemini_docs."""
    from local_agent.indexing.orchestrator import run_indexing

    mock_conn = MagicMock()
    mock_gmail_service = MagicMock()
    mock_docs_service = MagicMock()
    mock_vector_store = MagicMock()
    mock_vector_store.count.return_value = 100

    with patch('local_agent.indexing.orchestrator.index_emails', return_value=50) as mock_index_emails, \
         patch('local_agent.indexing.orchestrator.index_gemini_docs', return_value=25) as mock_index_docs:

        result = run_indexing(mock_conn, mock_gmail_service, mock_docs_service, mock_vector_store)

        mock_index_emails.assert_called_once_with(mock_conn, mock_vector_store)
        mock_index_docs.assert_called_once_with(mock_gmail_service, mock_docs_service, mock_vector_store, conn=mock_conn)

        assert result == {
            'email_chunks': 50,
            'doc_chunks': 25,
            'total_vectors': 100
        }
