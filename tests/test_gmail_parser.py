"""Tests for Gmail HTML parsing and link extraction."""
import pytest
import base64
from local_agent.gmail.parser import extract_html_body, extract_gdocs_links


def test_extract_html_body_multipart():
    """Should extract text/html part from multipart message."""
    html_content = "<html><body>Test content</body></html>"
    encoded = base64.urlsafe_b64encode(html_content.encode('utf-8')).decode('utf-8')

    message = {
        'payload': {
            'mimeType': 'multipart/alternative',
            'parts': [
                {'mimeType': 'text/plain', 'body': {'data': 'cGxhaW4gdGV4dA=='}},
                {'mimeType': 'text/html', 'body': {'data': encoded}}
            ]
        }
    }

    result = extract_html_body(message)
    assert result == html_content


def test_extract_html_body_simple():
    """Should extract body from simple (non-multipart) message."""
    html_content = "<html><body>Simple message</body></html>"
    encoded = base64.urlsafe_b64encode(html_content.encode('utf-8')).decode('utf-8')

    message = {
        'payload': {
            'mimeType': 'text/html',
            'body': {'data': encoded}
        }
    }

    result = extract_html_body(message)
    assert result == html_content


def test_extract_html_body_no_html():
    """Should return None when no HTML part found."""
    message = {
        'payload': {
            'mimeType': 'text/plain',
            'body': {'data': 'cGxhaW4gdGV4dA=='}
        }
    }

    result = extract_html_body(message)
    assert result is None


def test_extract_gdocs_links_finds_doc_urls():
    """Should find docs.google.com/document links in HTML."""
    html = """
    <html>
    <body>
    <a href="https://docs.google.com/document/d/abc123/edit">Doc 1</a>
    <a href="https://docs.google.com/document/d/xyz789/edit">Doc 2</a>
    </body>
    </html>
    """

    links = extract_gdocs_links(html)

    assert len(links) == 2
    assert "https://docs.google.com/document/d/abc123/edit" in links
    assert "https://docs.google.com/document/d/xyz789/edit" in links


def test_extract_gdocs_links_ignores_sheets():
    """Should ignore docs.google.com/spreadsheets links."""
    html = """
    <html>
    <body>
    <a href="https://docs.google.com/document/d/abc123/edit">Doc</a>
    <a href="https://docs.google.com/spreadsheets/d/xyz/edit">Sheet</a>
    </body>
    </html>
    """

    links = extract_gdocs_links(html)

    assert len(links) == 1
    assert "document/d/abc123" in links[0]


def test_extract_gdocs_links_ignores_slides():
    """Should ignore docs.google.com/presentation links."""
    html = """
    <html>
    <body>
    <a href="https://docs.google.com/document/d/abc123/edit">Doc</a>
    <a href="https://docs.google.com/presentation/d/ppt123/edit">Slides</a>
    </body>
    </html>
    """

    links = extract_gdocs_links(html)

    assert len(links) == 1
    assert "document/d/abc123" in links[0]


def test_extract_gdocs_links_empty_html():
    """Should return empty list for HTML with no links."""
    html = "<html><body>No links here</body></html>"

    links = extract_gdocs_links(html)

    assert links == []


def test_extract_gdocs_links_deduplicates():
    """Should return unique doc URLs only."""
    html = """
    <html>
    <body>
    <a href="https://docs.google.com/document/d/abc123/edit">Link 1</a>
    <a href="https://docs.google.com/document/d/abc123/edit">Link 2</a>
    <a href="https://docs.google.com/document/d/xyz789/edit">Link 3</a>
    </body>
    </html>
    """

    links = extract_gdocs_links(html)

    assert len(links) == 2
    assert "https://docs.google.com/document/d/abc123/edit" in links
    assert "https://docs.google.com/document/d/xyz789/edit" in links


def test_extract_html_body_multipart_nested():
    """Should handle nested multipart structures."""
    html_content = "<html><body>Nested content</body></html>"
    encoded = base64.urlsafe_b64encode(html_content.encode('utf-8')).decode('utf-8')

    message = {
        'payload': {
            'mimeType': 'multipart/mixed',
            'parts': [
                {
                    'mimeType': 'multipart/alternative',
                    'parts': [
                        {'mimeType': 'text/plain', 'body': {'data': 'cGxhaW4='}},
                        {'mimeType': 'text/html', 'body': {'data': encoded}}
                    ]
                }
            ]
        }
    }

    result = extract_html_body(message)
    assert result == html_content
