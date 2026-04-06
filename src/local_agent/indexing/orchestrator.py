"""End-to-end indexing pipeline connecting all modules."""
import os
import structlog
from anthropic import AnthropicVertex
from local_agent.indexing.action_items import extract_action_items
from local_agent.storage.models import get_all_messages, doc_already_processed, mark_doc_processed
from local_agent.gmail.labels import fetch_gemini_notes
from local_agent.gmail.client import fetch_message
from local_agent.gmail.parser import extract_html_body, extract_gdocs_links
from local_agent.gdocs.client import extract_doc_id_from_url, fetch_document
from local_agent.gdocs.extractor import extract_text_from_doc, split_summary_transcript
from local_agent.embeddings.chunker import chunk_email_message, chunk_gdoc_content
from local_agent.embeddings.vectorstore import VectorStore
from local_agent.indexing.hasher import filter_new_chunks

logger = structlog.get_logger()


def index_emails(conn, vector_store: VectorStore) -> int:
    """Index all emails from SQLite into the vector store.

    Args:
        conn: SQLite connection
        vector_store: VectorStore instance

    Returns:
        Count of new chunks added
    """
    messages = get_all_messages(conn)
    existing_hashes = vector_store.get_existing_hashes()

    all_chunks = []
    for msg in messages:
        metadata = {
            'message_id': msg['message_id'],
            'thread_id': msg['thread_id'],
            'subject': msg['subject'],
            'sender': msg['from_addr'],
            'date': str(msg['date'])
        }
        chunks = chunk_email_message(msg['body_text'] or '', metadata)
        all_chunks.extend(chunks)

    new_chunks = filter_new_chunks(all_chunks, existing_hashes)
    vector_store.add_chunks(new_chunks)

    logger.info("emails_indexed", total_messages=len(messages), new_chunks=len(new_chunks))
    return len(new_chunks)


def index_gemini_docs(gmail_service, docs_service, vector_store: VectorStore, conn=None) -> int:
    """Index Gemini meeting notes from Gmail/Docs APIs into vector store.

    Args:
        gmail_service: Gmail API service
        docs_service: Google Docs API service
        vector_store: VectorStore instance
        conn: SQLite connection (optional, for action item extraction)

    Returns:
        Count of new chunks added
    """
    gemini_messages = fetch_gemini_notes(gmail_service)
    existing_hashes = vector_store.get_existing_hashes()

    all_doc_chunks = []
    doc_count = 0

    for msg in gemini_messages:
        # Fetch full message
        full_message = fetch_message(gmail_service, msg['id'])
        html_body = extract_html_body(full_message)

        if not html_body:
            logger.warning("no_html_body", message_id=msg['id'])
            continue

        # Extract Google Docs links
        gdoc_urls = extract_gdocs_links(html_body)

        for url in gdoc_urls:
            doc_id = extract_doc_id_from_url(url)
            if not doc_id:
                logger.warning("no_doc_id_extracted", url=url)
                continue

            # Fetch document
            document = fetch_document(docs_service, doc_id)
            if document is None:
                # Permission error or not found - log and continue
                logger.warning("document_fetch_failed", doc_id=doc_id, url=url)
                continue

            doc_count += 1

            # Extract text and split sections
            full_text = extract_text_from_doc(document)
            summary, transcript = split_summary_transcript(full_text)

            # Build metadata
            doc_metadata = {
                'doc_id': doc_id,
                'doc_title': document.get('title', ''),
                'doc_url': url
            }

            # Chunk the document
            chunks = chunk_gdoc_content(summary, transcript, doc_metadata)
            all_doc_chunks.extend(chunks)

            # Extract action items from new docs
            if conn is not None and not doc_already_processed(conn, doc_id):
                try:
                    ai_client = AnthropicVertex(
                        project_id=os.getenv("ANTHROPIC_VERTEX_PROJECT_ID", "itpc-gcp-hcm-pe-eng-claude"),
                        region=os.getenv("CLOUD_ML_REGION", "us-east5"),
                    )
                    extract_action_items(full_text, document.get('title', ''), doc_id, conn, ai_client)
                except Exception as e:
                    logger.warning("action_item_extraction_error", doc_id=doc_id, error=str(e))
                mark_doc_processed(conn, doc_id)

    # Filter and add new chunks
    new_chunks = filter_new_chunks(all_doc_chunks, existing_hashes)
    vector_store.add_chunks(new_chunks)

    logger.info("gemini_docs_indexed", total_docs=doc_count, new_chunks=len(new_chunks))
    return len(new_chunks)


def run_indexing(conn, gmail_service, docs_service, vector_store: VectorStore) -> dict:
    """Run full indexing pipeline for emails and Gemini docs.

    Args:
        conn: SQLite connection
        gmail_service: Gmail API service
        docs_service: Google Docs API service
        vector_store: VectorStore instance

    Returns:
        Dict with email_chunks, doc_chunks, and total_vectors counts
    """
    email_count = index_emails(conn, vector_store)
    doc_count = index_gemini_docs(gmail_service, docs_service, vector_store, conn=conn)

    total = vector_store.count()
    logger.info("indexing_complete", email_chunks=email_count, doc_chunks=doc_count, total_vectors=total)

    return {
        'email_chunks': email_count,
        'doc_chunks': doc_count,
        'total_vectors': total
    }
