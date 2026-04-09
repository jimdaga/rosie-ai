"""Recursive text extraction from Google Doc structure."""
import re
import structlog

logger = structlog.get_logger()


def _read_structural_elements(elements) -> list[str]:
    """Recursively extract text from structural elements."""
    text_parts = []

    for element in elements:
        # Handle paragraph elements
        if 'paragraph' in element:
            paragraph = element['paragraph']
            for elem in paragraph.get('elements', []):
                if 'textRun' in elem:
                    text_parts.append(elem['textRun'].get('content', ''))

        # Handle table elements
        elif 'table' in element:
            table = element['table']
            for row in table.get('tableRows', []):
                for cell in row.get('tableCells', []):
                    # Recurse into cell content
                    cell_content = cell.get('content', [])
                    text_parts.extend(_read_structural_elements(cell_content))

        # Handle table of contents
        elif 'tableOfContents' in element:
            toc = element['tableOfContents']
            toc_content = toc.get('content', [])
            text_parts.extend(_read_structural_elements(toc_content))

    return text_parts


def _extract_from_body(body: dict) -> str:
    """Extract text from a document body (tab or legacy)."""
    content = body.get('content', [])
    return ''.join(_read_structural_elements(content))


def extract_text_from_doc(document: dict) -> str:
    """Extract all text from Google Doc recursively, including all tabs.

    Handles both the legacy body-only format and the newer tabs format
    (returned when includeTabsContent=True).

    Args:
        document: Google Docs API document response

    Returns:
        Concatenated text string from all structural elements across all tabs
    """
    tabs = document.get('tabs', [])

    if tabs:
        # Tabs format: iterate all tabs and concatenate with tab title headers
        tab_texts = []
        for tab in tabs:
            doc_tab = tab.get('documentTab', {})
            tab_title = tab.get('tabProperties', {}).get('title', '')
            body = doc_tab.get('body', {})
            text = _extract_from_body(body)
            if text.strip():
                if tab_title:
                    tab_texts.append(f"{tab_title}\n{text}")
                else:
                    tab_texts.append(text)

            # Process child tabs recursively
            for child_tab in tab.get('childTabs', []):
                child_text = _extract_tab_text(child_tab)
                if child_text.strip():
                    tab_texts.append(child_text)

        return '\n'.join(tab_texts)
    else:
        # Legacy format: single body
        body = document.get('body', {})
        return _extract_from_body(body)


def _extract_tab_text(tab: dict) -> str:
    """Extract text from a single tab, including child tabs."""
    doc_tab = tab.get('documentTab', {})
    tab_title = tab.get('tabProperties', {}).get('title', '')
    body = doc_tab.get('body', {})
    text = _extract_from_body(body)

    parts = []
    if text.strip():
        if tab_title:
            parts.append(f"{tab_title}\n{text}")
        else:
            parts.append(text)

    for child_tab in tab.get('childTabs', []):
        child_text = _extract_tab_text(child_tab)
        if child_text.strip():
            parts.append(child_text)

    return '\n'.join(parts)


def split_summary_transcript(full_text: str) -> tuple[str, str]:
    """Split document text into summary and transcript sections.

    Args:
        full_text: Full document text

    Returns:
        Tuple of (summary, transcript). If no boundary found, returns (full_text, "")
    """
    # Match "Transcript", "Full Transcript", or "Recording" as boundary headings
    # Case-insensitive, must be on its own line
    pattern = r'^(?:Full\s+)?(?:Transcript|Recording)\s*$'
    match = re.search(pattern, full_text, re.MULTILINE | re.IGNORECASE)

    if match:
        # Split at the heading position
        split_pos = match.start()
        summary = full_text[:split_pos].strip()
        transcript = full_text[match.end():].strip()
        return (summary, transcript)
    else:
        # No boundary found - treat entire doc as summary
        logger.info("no_transcript_boundary", doc_length=len(full_text))
        return (full_text.strip(), "")
