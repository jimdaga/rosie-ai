"""Tests for Google Docs text extraction."""
import pytest
from local_agent.gdocs.extractor import extract_text_from_doc, split_summary_transcript


def test_extract_text_paragraphs(sample_gdoc_response):
    """Should extract text from paragraph elements."""
    text = extract_text_from_doc(sample_gdoc_response)

    assert "Meeting Summary\n" in text
    assert "We discussed the Q2 roadmap.\n" in text
    assert "Transcript\n" in text
    assert "Alice: Let us begin.\n" in text
    assert "Bob: Sounds good.\n" in text


def test_extract_text_tables(sample_gdoc_with_table):
    """Should extract text from nested table cells."""
    text = extract_text_from_doc(sample_gdoc_with_table)

    assert "Introduction\n" in text
    assert "Cell A1\n" in text
    assert "Cell A2\n" in text
    assert "Cell B1\n" in text
    assert "Cell B2\n" in text
    assert "Conclusion\n" in text


def test_extract_text_mixed():
    """Should extract text from paragraphs + tables combined."""
    doc = {
        'body': {
            'content': [
                {'paragraph': {'elements': [{'textRun': {'content': 'Header\n'}}]}},
                {
                    'table': {
                        'tableRows': [
                            {
                                'tableCells': [
                                    {'content': [{'paragraph': {'elements': [{'textRun': {'content': 'Data\n'}}]}}]}
                                ]
                            }
                        ]
                    }
                },
                {'paragraph': {'elements': [{'textRun': {'content': 'Footer\n'}}]}}
            ]
        }
    }

    text = extract_text_from_doc(doc)

    assert "Header\n" in text
    assert "Data\n" in text
    assert "Footer\n" in text


def test_extract_text_empty_doc():
    """Should return empty string for empty document body."""
    doc = {'body': {'content': []}}

    text = extract_text_from_doc(doc)

    assert text == ""


def test_split_summary_transcript_with_heading(sample_gdoc_response):
    """Should split on 'Transcript' heading."""
    full_text = extract_text_from_doc(sample_gdoc_response)
    summary, transcript = split_summary_transcript(full_text)

    assert "Meeting Summary" in summary
    assert "We discussed the Q2 roadmap" in summary
    assert "Transcript" not in summary

    assert "Alice: Let us begin" in transcript
    assert "Bob: Sounds good" in transcript


def test_split_summary_transcript_full_transcript():
    """Should split on 'Full Transcript' heading."""
    full_text = """Meeting notes here.

Some details.

Full Transcript

Speaker 1: Hello.
Speaker 2: Hi there."""

    summary, transcript = split_summary_transcript(full_text)

    assert "Meeting notes here" in summary
    assert "Some details" in summary
    assert "Full Transcript" not in summary

    assert "Speaker 1: Hello" in transcript
    assert "Speaker 2: Hi there" in transcript


def test_split_summary_transcript_no_boundary():
    """Should return full text as summary and empty transcript when no boundary found."""
    full_text = "Just a summary.\nNo transcript section."

    summary, transcript = split_summary_transcript(full_text)

    assert summary == "Just a summary.\nNo transcript section."
    assert transcript == ""


def test_split_summary_transcript_case_insensitive():
    """Should match heading case-insensitively."""
    full_text = """Summary section.

TRANSCRIPT

Voice content here."""

    summary, transcript = split_summary_transcript(full_text)

    assert "Summary section" in summary
    assert "Voice content here" in transcript


def test_split_summary_transcript_recording_boundary():
    """Should also match 'Recording' as alternate boundary heading."""
    full_text = """Meeting summary.

Recording

Audio transcript here."""

    summary, transcript = split_summary_transcript(full_text)

    assert "Meeting summary" in summary
    assert "Audio transcript here" in transcript


def test_extract_text_from_tabs():
    """Should extract text from all tabs when includeTabsContent=True format."""
    doc = {
        'title': 'Meeting with Tabs',
        'documentId': 'tabs123',
        'tabs': [
            {
                'tabProperties': {'title': 'Summary'},
                'documentTab': {
                    'body': {
                        'content': [
                            {'paragraph': {'elements': [{'textRun': {'content': 'Key decisions made.\n'}}]}},
                        ]
                    }
                },
                'childTabs': []
            },
            {
                'tabProperties': {'title': 'Transcript'},
                'documentTab': {
                    'body': {
                        'content': [
                            {'paragraph': {'elements': [{'textRun': {'content': 'Stephen: The main concern is support.\n'}}]}},
                            {'paragraph': {'elements': [{'textRun': {'content': 'Jim: Agreed, we need a plan.\n'}}]}},
                        ]
                    }
                },
                'childTabs': []
            }
        ]
    }

    text = extract_text_from_doc(doc)

    assert "Key decisions made." in text
    assert "Stephen: The main concern is support." in text
    assert "Jim: Agreed, we need a plan." in text
    # Tab titles should appear as headers
    assert "Summary" in text
    assert "Transcript" in text


def test_extract_text_tabs_with_split():
    """Should correctly split summary/transcript when content comes from separate tabs."""
    doc = {
        'title': 'Tabbed Meeting Notes',
        'documentId': 'tabs456',
        'tabs': [
            {
                'tabProperties': {'title': 'Notes'},
                'documentTab': {
                    'body': {
                        'content': [
                            {'paragraph': {'elements': [{'textRun': {'content': 'Action items discussed.\n'}}]}},
                        ]
                    }
                },
                'childTabs': []
            },
            {
                'tabProperties': {'title': 'Transcript'},
                'documentTab': {
                    'body': {
                        'content': [
                            {'paragraph': {'elements': [{'textRun': {'content': 'Speaker A: Hello everyone.\n'}}]}},
                        ]
                    }
                },
                'childTabs': []
            }
        ]
    }

    text = extract_text_from_doc(doc)
    summary, transcript = split_summary_transcript(text)

    assert "Action items discussed" in summary
    assert "Speaker A: Hello everyone" in transcript


def test_extract_text_tabs_with_child_tabs():
    """Should extract text from nested child tabs."""
    doc = {
        'title': 'Nested Tabs Doc',
        'documentId': 'nested789',
        'tabs': [
            {
                'tabProperties': {'title': 'Main'},
                'documentTab': {
                    'body': {
                        'content': [
                            {'paragraph': {'elements': [{'textRun': {'content': 'Main content.\n'}}]}},
                        ]
                    }
                },
                'childTabs': [
                    {
                        'tabProperties': {'title': 'Sub-notes'},
                        'documentTab': {
                            'body': {
                                'content': [
                                    {'paragraph': {'elements': [{'textRun': {'content': 'Child tab content.\n'}}]}},
                                ]
                            }
                        },
                        'childTabs': []
                    }
                ]
            }
        ]
    }

    text = extract_text_from_doc(doc)

    assert "Main content." in text
    assert "Child tab content." in text
