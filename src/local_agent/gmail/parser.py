"""HTML email parsing and Google Docs link extraction."""
import base64
from bs4 import BeautifulSoup


def extract_html_body(gmail_message: dict) -> str | None:
    """Extract HTML body from Gmail message payload.

    Args:
        gmail_message: Gmail API message response (full format)

    Returns:
        Decoded HTML string or None if no HTML part found
    """
    payload = gmail_message.get('payload', {})

    def find_html_part(parts):
        """Recursively find text/html part in nested structures."""
        for part in parts:
            if part.get('mimeType') == 'text/html':
                data = part.get('body', {}).get('data')
                if data:
                    return data
            # Handle nested multipart
            if 'parts' in part:
                result = find_html_part(part['parts'])
                if result:
                    return result
        return None

    # Check if payload has parts (multipart message)
    if 'parts' in payload:
        encoded_data = find_html_part(payload['parts'])
    else:
        # Simple message without parts
        if payload.get('mimeType') == 'text/html':
            encoded_data = payload.get('body', {}).get('data')
        else:
            encoded_data = None

    if not encoded_data:
        return None

    # Decode base64url
    decoded_data = encoded_data.replace('-', '+').replace('_', '/')
    html_bytes = base64.b64decode(decoded_data)
    return html_bytes.decode('utf-8', errors='ignore')


def extract_gdocs_links(html_body: str) -> list[str]:
    """Extract Google Docs document links from HTML.

    Args:
        html_body: HTML content

    Returns:
        List of unique Google Docs URLs (documents only, no sheets/slides)
    """
    soup = BeautifulSoup(html_body, 'lxml')
    links = []

    for a_tag in soup.find_all('a', href=True):
        href = a_tag['href']
        # Only include Google Docs documents (not spreadsheets or presentations)
        if 'docs.google.com/document' in href:
            links.append(href)

    # Deduplicate while preserving order
    return list(dict.fromkeys(links))
