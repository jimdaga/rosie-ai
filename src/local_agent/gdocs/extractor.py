"""Recursive text extraction from Google Doc structure."""
import re
import structlog

logger = structlog.get_logger()


def extract_text_from_doc(document: dict) -> str:
    """Extract all text from Google Doc recursively.

    Args:
        document: Google Docs API document response

    Returns:
        Concatenated text string from all structural elements
    """
    content = document.get('body', {}).get('content', [])

    def read_structural_elements(elements) -> list[str]:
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
                        text_parts.extend(read_structural_elements(cell_content))

            # Handle table of contents
            elif 'tableOfContents' in element:
                toc = element['tableOfContents']
                toc_content = toc.get('content', [])
                text_parts.extend(read_structural_elements(toc_content))

        return text_parts

    text_parts = read_structural_elements(content)
    return ''.join(text_parts)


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
