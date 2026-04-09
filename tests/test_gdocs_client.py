"""Tests for Google Docs API client."""
import pytest
from unittest.mock import MagicMock, patch
from googleapiclient.errors import HttpError
from local_agent.gdocs.client import build_docs_service, fetch_document, extract_doc_id_from_url


def test_build_docs_service(mock_credentials):
    """Should return a Google Docs API service object."""
    with patch('local_agent.gdocs.client.build') as mock_build:
        mock_service = MagicMock()
        mock_build.return_value = mock_service

        service = build_docs_service(mock_credentials)

        assert service == mock_service
        mock_build.assert_called_once_with('docs', 'v1', credentials=mock_credentials)


def test_fetch_document_success(sample_gdoc_response):
    """Should return document dict for valid doc ID."""
    service = MagicMock()

    # Set up the mock chain properly
    mock_get = MagicMock()
    mock_get.execute.return_value = sample_gdoc_response
    service.documents().get.return_value = mock_get

    doc = fetch_document(service, 'abc123')

    assert doc == sample_gdoc_response
    assert doc['documentId'] == 'abc123'
    service.documents().get.assert_called_once_with(documentId='abc123', includeTabsContent=True)


def test_fetch_document_permission_error():
    """Should log warning on 403 and return None (not raise)."""
    service = MagicMock()

    # Mock 403 error
    error_resp = MagicMock()
    error_resp.status = 403
    http_error = HttpError(resp=error_resp, content=b'Permission denied')

    mock_get = MagicMock()
    mock_get.execute.side_effect = http_error
    service.documents().get.return_value = mock_get

    doc = fetch_document(service, 'forbidden123')

    # Should return None (not raise) on 403
    assert doc is None


def test_fetch_document_not_found():
    """Should log warning on 404 and return None."""
    service = MagicMock()

    # Mock 404 error
    error_resp = MagicMock()
    error_resp.status = 404
    http_error = HttpError(resp=error_resp, content=b'Not found')

    mock_get = MagicMock()
    mock_get.execute.side_effect = http_error
    service.documents().get.return_value = mock_get

    doc = fetch_document(service, 'notfound123')

    # Should return None (not raise) on 404
    assert doc is None


def test_extract_doc_id_from_url():
    """Should extract document ID from Google Docs URL."""
    # Standard edit URL
    url1 = "https://docs.google.com/document/d/abc123xyz/edit"
    assert extract_doc_id_from_url(url1) == "abc123xyz"

    # URL with additional parameters
    url2 = "https://docs.google.com/document/d/def456/edit?usp=sharing"
    assert extract_doc_id_from_url(url2) == "def456"

    # URL with hyphens and underscores
    url3 = "https://docs.google.com/document/d/abc-123_XYZ/edit"
    assert extract_doc_id_from_url(url3) == "abc-123_XYZ"

    # Invalid URL
    url4 = "https://example.com/not-a-doc"
    assert extract_doc_id_from_url(url4) is None
