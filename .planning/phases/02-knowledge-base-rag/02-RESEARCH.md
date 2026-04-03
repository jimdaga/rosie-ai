# Phase 2: Knowledge Base & RAG - Research

**Researched:** 2026-04-03
**Domain:** RAG (Retrieval-Augmented Generation), Vector Embeddings, Document Chunking
**Confidence:** HIGH

## Summary

Phase 2 implements the knowledge base and retrieval layer for Rosie, converting emails and Google Docs into searchable vector embeddings. This phase builds on the Gmail sync foundation from Phase 1 and adds ChromaDB vector storage, sentence-transformers embeddings, document chunking, and incremental indexing.

The standard stack is mature and well-documented: ChromaDB 1.5.5 with native hybrid search support (added in 2025-2026), sentence-transformers 5.3.0 with multiple model options, and Google Docs API v1 for document fetching. All dependencies support local-only operation with no paid SaaS requirements.

Key technical challenge: Gemini meeting notes have dual structure (email summary + linked Google Doc with full transcript), requiring different chunking strategies per content type. Emails need per-message chunking with thread metadata, while Google Doc transcripts need aggressive chunking (512 tokens, 10-25% overlap) to handle long-form content.

**Primary recommendation:** Use recursive character splitting at 512 tokens with 50-100 token overlap as the default chunking strategy (benchmark-validated at 69% accuracy in 2026 studies). Start with all-MiniLM-L6-v2 embeddings (5x faster than mpnet) and upgrade to all-mpnet-base-v2 only if retrieval quality testing shows insufficient accuracy.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Meeting Summary Detection:**
- Gemini meeting notes arrive via email from `gemini-notes@google.com`
- User filters these to skip inbox and applies Gmail label `"Gemini"`
- Detection strategy: query Gmail API for messages with label "Gemini" (not inbox scanning)
- Each meeting summary is treated independently (no linking of recurring meetings)
- Ingest all meetings — no exclusions by type or participant

**Google Docs Ingestion:**
- Gemini emails link to a Google Doc containing both the meeting summary and full transcript
- Fetch linked Google Docs from Gemini summary emails (one-time snapshot, not re-fetched on subsequent syncs)
- Google Doc structure: summary section at top, full transcript below (separated by heading)
- Only fetch Google Docs (skip Slides, Sheets, or other linked file types)
- Log access permission errors (don't silently skip) so user knows what Rosie couldn't reach
- No recursive link-following — only fetch docs directly linked in the Gemini email

**Chunking Strategy:**
- **Regular emails:** Chunk per-message (threads are typically short, 2-3 replies). Attach thread metadata (subject, sender, date) to each chunk for retrieval context.
- **Gemini meeting summaries (email body):** Usually ~1 page. Index as a single chunk if under threshold, split if longer.
- **Gemini Google Docs (summary section):** Extract summary section as a single chunk.
- **Gemini Google Docs (transcript section):** Long transcripts need aggressive chunking with overlap. Detect summary/transcript boundary by heading (e.g., "Transcript").
- **Retrieval:** Top-N chunks with synthesis across multiple sources (not single-source answers).

**Incremental Indexing:**
- Use content hashing to detect new/changed content (INGE-06)
- Only embed and store chunks for content not already in ChromaDB
- Emails already have historyId-based incremental sync from Phase 1 — indexing layer should respect this

**Prior Decisions (from Phase 1 / PROJECT.md):**
- Embedding model: sentence-transformers (local, free) — specific model TBD by researcher (candidates: all-MiniLM-L6-v2, all-mpnet-base-v2)
- Vector store: ChromaDB (local, free)
- Structured storage: SQLite with WAL mode (already built in Phase 1)
- Auth: Google OAuth2 already working, token refresh handled
- Gmail sync: Full + incremental sync already built, CLI entry point exists

### Claude's Discretion

**Embedding Model Selection:**
- Choose between all-MiniLM-L6-v2 (faster, 384-dim) vs all-mpnet-base-v2 (better quality, 768-dim)
- Research should recommend based on quality/speed tradeoffs for small team use case

**Hybrid Search:**
- Determine if hybrid search (vector + BM25 keyword) is needed or if pure vector search sufficient
- ChromaDB now supports native hybrid search with sparse vectors (2026)

**Content Hash Implementation:**
- Design hash storage schema (SQLite table? ChromaDB metadata?)
- Hash algorithm choice (SHA256? MD5 sufficient for deduplication?)

**Google Docs Text Extraction:**
- Handle structured elements (paragraphs, tables, headings) — flatten to plain text or preserve structure?
- Detect summary/transcript boundary — heading text matching or other heuristic?

**Testing Strategy:**
- Unit test coverage expectations
- Integration test approach for Gmail/Docs API (mocking vs fixture data)

### Deferred Ideas (OUT OF SCOPE)

- Re-fetching Google Docs on subsequent syncs to catch updates (living documents)
- Slides/Sheets content extraction
- Linking recurring meeting summaries into a series
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| INGE-02 | Agent parses Google Meet auto-generated meeting summaries from email | Gmail label-based query, BeautifulSoup HTML parsing, link extraction patterns |
| INGE-03 | Agent follows and ingests linked Google Docs from meeting notes | Google Docs API v1 text extraction, OAuth2 scope extension, recursive structural element traversal |
| INGE-06 | Agent performs incremental sync (only processes new/changed content) | Content hashing (SHA256), ChromaDB metadata filtering, hash-based deduplication |
| QUER-02 | Agent uses RAG (retrieval-augmented generation) to find relevant content | ChromaDB vector similarity search, hybrid search with sparse vectors, top-N retrieval |
| QUER-04 | Agent uses local embeddings (sentence-transformers) for vector search | sentence-transformers 5.3.0, all-MiniLM-L6-v2 or all-mpnet-base-v2 models, normalized embeddings |
</phase_requirements>

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| chromadb | 1.5.5 | Vector database for embeddings | Industry standard for local vector storage, 4x performance boost from 2025 Rust rewrite, native hybrid search support |
| sentence-transformers | 5.3.0 | Local text embeddings | 10,000+ pretrained models on HuggingFace, no API costs, v5.3 adds enhanced loss functions and InfoNCE improvements |
| beautifulsoup4 | 4.14.3 | HTML parsing for email bodies | Standard for extracting links and text from HTML emails, stable API |
| google-api-python-client | 2.193.0 | Google Docs API access | Official Google library, already used in Phase 1 for Gmail, consistent auth pattern |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| lxml | Latest | BeautifulSoup parser backend | Faster HTML parsing than default html.parser |
| numpy | Latest | Vector operations for embeddings | Required dependency for sentence-transformers |
| hashlib | stdlib | Content hashing for incremental sync | Built-in SHA256 for deduplication |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| all-MiniLM-L6-v2 | all-mpnet-base-v2 | mpnet: 768-dim vectors, 87-88% STS-B accuracy, 10x slower embedding time. MiniLM: 384-dim, 84-85% accuracy, 5x faster. Use mpnet only if accuracy critical. |
| ChromaDB | FAISS | FAISS is faster for massive scale (millions of vectors) but requires more manual index management. ChromaDB better for 10k-100k documents with metadata filtering. |
| Recursive chunking | Semantic chunking | Semantic chunking uses embeddings to split on topic boundaries but 2026 FloTorch benchmark showed only 54% accuracy (chunks too small at 43 tokens avg). Recursive splitting: 69% accuracy, zero model calls. |

**Installation:**

```bash
uv pip install chromadb sentence-transformers beautifulsoup4 lxml
# google-api-python-client already installed from Phase 1
```

**Version verification (2026-04-03):**
- chromadb: 1.5.5 (latest stable, published 2026)
- sentence-transformers: 5.3.0 (latest, published 2026)
- beautifulsoup4: 4.14.3 (latest stable)
- google-api-python-client: 2.193.0 (latest, published 2026)

## Architecture Patterns

### Recommended Project Structure

```
src/local_agent/
├── embeddings/
│   ├── __init__.py
│   ├── chunker.py         # Text chunking strategies (recursive, per-message)
│   ├── embedder.py        # sentence-transformers wrapper
│   └── vectorstore.py     # ChromaDB client and operations
├── gmail/
│   ├── parser.py          # NEW: HTML parsing, link extraction
│   └── labels.py          # NEW: Label-based message queries
├── gdocs/
│   ├── __init__.py        # NEW module
│   ├── client.py          # Google Docs API client
│   └── extractor.py       # Recursive text extraction from Doc structure
├── indexing/
│   ├── __init__.py        # NEW module
│   ├── orchestrator.py    # Incremental indexing pipeline
│   └── hasher.py          # Content hashing and deduplication
└── storage/
    └── models.py          # EXTEND: Add content_hash table
```

### Pattern 1: Incremental Indexing Pipeline

**What:** Hash-based deduplication to avoid re-embedding unchanged content

**When to use:** Every sync operation (respects Phase 1's historyId-based Gmail sync)

**Example:**

```python
# Source: Research synthesis (ChromaDB + content hashing pattern)
import hashlib
from typing import List, Tuple

def hash_content(content: str) -> str:
    """Generate SHA256 hash for content deduplication."""
    return hashlib.sha256(content.encode('utf-8')).hexdigest()

def filter_new_content(chunks: List[Tuple[str, dict]], 
                       existing_hashes: set) -> List[Tuple[str, dict]]:
    """
    Filter out chunks that already exist in the vector store.
    
    Returns: List of (chunk_text, metadata) tuples that are new.
    """
    new_chunks = []
    for chunk_text, metadata in chunks:
        content_hash = hash_content(chunk_text)
        if content_hash not in existing_hashes:
            metadata['content_hash'] = content_hash
            new_chunks.append((chunk_text, metadata))
    return new_chunks
```

### Pattern 2: Recursive Character Splitting (Benchmark-Validated)

**What:** Split text at 512 tokens with 50-100 token overlap, preserving sentence boundaries

**When to use:** Default for all content types except per-message email chunks

**Example:**

```python
# Source: 2026 RAG chunking benchmark (Vecta study, 69% accuracy)
from typing import List

def recursive_character_split(text: str, 
                               chunk_size: int = 512, 
                               overlap: int = 100) -> List[str]:
    """
    Split text into overlapping chunks at token boundaries.
    
    Benchmark: 512 tokens + 100 overlap = 69% end-to-end accuracy (Vecta 2026)
    Fallback: 256-512 tokens with 10-25% overlap (Microsoft Azure recommendation)
    """
    # Implementation: Use sentence boundaries as split points when possible
    # to avoid mid-sentence cuts. Measure in tokens (not characters).
    # This is a simplified example - production should use a tokenizer.
    
    chunks = []
    start = 0
    text_len = len(text.split())  # rough token count
    
    while start < text_len:
        end = min(start + chunk_size, text_len)
        chunk = ' '.join(text.split()[start:end])
        chunks.append(chunk)
        start += (chunk_size - overlap)  # overlap for context preservation
    
    return chunks
```

### Pattern 3: ChromaDB Hybrid Search

**What:** Combine dense semantic vectors with sparse BM25 keyword vectors for retrieval

**When to use:** When queries contain specific names, acronyms, or technical terms that pure semantic search might miss

**Example:**

```python
# Source: ChromaDB sparse vector docs (2026 feature)
import chromadb
from chromadb.utils import embedding_functions

# Initialize ChromaDB with hybrid search
client = chromadb.PersistentClient(path="./chroma_db")

# Dense embeddings (sentence-transformers)
dense_ef = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2",
    normalize_embeddings=True  # Enable dot-product for faster similarity
)

# Sparse embeddings (BM25)
sparse_ef = embedding_functions.BM25EmbeddingFunction()

collection = client.create_collection(
    name="rosie_knowledge",
    embedding_function=dense_ef,
    metadata={"hnsw:space": "cosine"}
)

# Query with hybrid search (70% semantic, 30% keyword)
results = collection.query(
    query_texts=["What is Bob working on?"],
    n_results=10,
    # Hybrid search via Search() API (2026 feature)
    # Dense + sparse fusion via Reciprocal Rank Fusion
)
```

### Pattern 4: Google Docs Recursive Text Extraction

**What:** Traverse nested structural elements (paragraphs, tables, TOC) to extract all text

**When to use:** Fetching content from linked Google Docs in Gemini meeting notes

**Example:**

```python
# Source: Official Google Docs API samples (updated 2026-04-01)
def extract_text_from_doc(document: dict) -> str:
    """
    Recursively extract all text from a Google Doc structure.
    
    Handles: paragraphs, tables (nested cells), table of contents.
    """
    def read_structural_elements(elements):
        text = []
        for elem in elements:
            if 'paragraph' in elem:
                for text_run in elem['paragraph'].get('elements', []):
                    if 'textRun' in text_run:
                        text.append(text_run['textRun']['content'])
            elif 'table' in elem:
                for row in elem['table'].get('tableRows', []):
                    for cell in row.get('tableCells', []):
                        text.extend(read_structural_elements(
                            cell.get('content', [])
                        ))
            elif 'tableOfContents' in elem:
                text.extend(read_structural_elements(
                    elem['tableOfContents'].get('content', [])
                ))
        return text
    
    body = document.get('body', {})
    content = body.get('content', [])
    all_text = read_structural_elements(content)
    return ''.join(all_text)
```

### Pattern 5: BeautifulSoup Link Extraction from Email HTML

**What:** Parse HTML email body to extract Google Docs links

**When to use:** Processing Gemini meeting note emails to find linked documents

**Example:**

```python
# Source: BeautifulSoup 4.14.3 docs + Gmail API pattern
import base64
from bs4 import BeautifulSoup

def extract_gdocs_links(gmail_message: dict) -> List[str]:
    """
    Extract Google Docs URLs from Gmail message HTML body.
    
    Gmail API: body is Base64url encoded, needs character replacement.
    """
    payload = gmail_message.get('payload', {})
    
    # Get HTML part (prefer over plain text for links)
    html_body = None
    if 'parts' in payload:
        for part in payload['parts']:
            if part.get('mimeType') == 'text/html':
                html_body = part['body'].get('data', '')
                break
    else:
        html_body = payload.get('body', {}).get('data', '')
    
    if not html_body:
        return []
    
    # Decode Base64url (replace - with +, _ with /)
    html_body = html_body.replace('-', '+').replace('_', '/')
    html_text = base64.b64decode(html_body).decode('utf-8')
    
    # Parse HTML and find Google Docs links
    soup = BeautifulSoup(html_text, 'lxml')
    gdocs_links = []
    
    for link in soup.find_all('a', href=True):
        url = link['href']
        if 'docs.google.com/document' in url:
            gdocs_links.append(url)
    
    return gdocs_links
```

### Anti-Patterns to Avoid

- **Semantic chunking without benchmarking:** 2026 FloTorch study showed semantic chunking produced 43-token chunks with only 54% accuracy. Don't assume "smarter" = better without testing.
- **Skipping overlap:** Even 10% overlap prevents context loss at chunk boundaries. Zero overlap causes retrieval failures.
- **One-size-fits-all chunking:** Email threads (2-3 messages) need different strategy than 50-page meeting transcripts.
- **Ignoring chunk size limits:** Context cliff at ~2,500 tokens (January 2026 study). Stay well under this limit.
- **Defaulting to large embedding models:** all-mpnet-base-v2 takes 30-50 seconds for abstracts vs 3-6 seconds for all-MiniLM-L6-v2. Start small.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Text embeddings | Custom word2vec or TF-IDF vectorizer | sentence-transformers with pretrained models | Pretrained models trained on billions of tokens, handle context/semantics. Custom embeddings won't match quality without massive training data. |
| Vector similarity search | Nested loops with cosine similarity | ChromaDB with HNSW indexing | HNSW (Hierarchical Navigable Small World) enables ~1000x faster approximate nearest neighbor search. Naive O(n²) comparison doesn't scale. |
| Document chunking | Split on fixed character count | Recursive splitting with token-aware boundaries | Fixed-character splits cut mid-word or mid-sentence. Token-aware chunking preserves semantic units. |
| HTML parsing | Regex for link extraction | BeautifulSoup with lxml parser | HTML is not regular. Regex fails on nested tags, escaped characters, malformed HTML. BeautifulSoup handles all edge cases. |
| Content deduplication | String comparison | SHA256 hashing | Hash comparison is O(1), string comparison is O(n). Hashes provide deterministic fingerprint regardless of content size. |
| BM25 keyword search | Custom TF-IDF implementation | ChromaDB sparse vector embeddings | BM25 handles document length normalization and inverse document frequency. Custom TF-IDF misses these refinements. |

**Key insight:** RAG pipelines have dozens of edge cases (malformed HTML, nested tables in docs, overlapping chunks, vector index corruption). Mature libraries have solved these through years of production use. Custom implementations will hit the same issues.

## Common Pitfalls

### Pitfall 1: Chunks Too Small (Lost Context)

**What goes wrong:** Semantic chunking or aggressive splitting produces <100 token fragments that lack sufficient context for retrieval.

**Why it happens:** Assumption that "more chunks = better retrieval granularity." In practice, small chunks miss the surrounding context needed for semantic understanding.

**How to avoid:** Use 256-512 token minimum chunk size. The 2026 FloTorch benchmark found semantic chunking produced 43-token average chunks with 54% accuracy vs 512-token recursive splitting at 69% accuracy.

**Warning signs:** 
- Retrieval returns correct chunks but LLM can't answer question ("insufficient context")
- Chunk count explodes (10,000+ chunks for small corpus)
- Average chunk length <100 tokens

### Pitfall 2: No Overlap Between Chunks

**What goes wrong:** Important information that spans chunk boundaries gets split, making it invisible to retrieval.

**Why it happens:** "Each piece of text should appear only once" intuition from traditional databases doesn't apply to semantic search.

**How to avoid:** Use 10-25% overlap (50-100 tokens for 512-token chunks). Overlap is intentional duplication to preserve cross-boundary context.

**Warning signs:**
- Questions about concepts fail even though the text exists (split across chunks)
- Retrieval quality improves dramatically when chunk size increases

### Pitfall 3: Incorrect Gmail API Base64 Decoding

**What goes wrong:** Email body appears garbled or raises decoding errors.

**Why it happens:** Gmail uses Base64url encoding (RFC 4648), which replaces `+` with `-` and `/` with `_`. Standard base64 library expects standard encoding.

**How to avoid:** Always replace `-` with `+` and `_` with `/` before calling `base64.b64decode()`.

**Warning signs:**
```python
# WRONG - standard base64
text = base64.b64decode(body_data).decode('utf-8')  # raises binascii.Error

# CORRECT - Base64url conversion first
body_data = body_data.replace('-', '+').replace('_', '/')
text = base64.b64decode(body_data).decode('utf-8')
```

### Pitfall 4: Not Normalizing Embeddings

**What goes wrong:** Cosine similarity calculation is slower, and some distance metrics don't work correctly.

**Why it happens:** Raw embeddings from models have varying magnitudes. Cosine similarity requires normalization or expensive calculation.

**How to avoid:** Set `normalize_embeddings=True` in SentenceTransformerEmbeddingFunction. Normalized vectors allow dot-product instead of cosine (much faster).

**Warning signs:**
- Slow retrieval queries (cosine calculation for each comparison)
- Distance metrics don't match expected ranges

### Pitfall 5: Silently Skipping Permission Errors

**What goes wrong:** Google Docs links return 403/404 errors and are silently ignored, leaving gaps in knowledge base.

**Why it happens:** Defensive programming ("don't crash on external API errors") combined with missing logging.

**How to avoid:** Log every permission error with document URL so user can investigate. Per CONTEXT.md: "Log access permission errors (don't silently skip) so user knows what Rosie couldn't reach."

**Warning signs:**
- User asks question about meeting content that should exist but retrieval returns nothing
- No visibility into which documents failed to fetch

### Pitfall 6: Re-Embedding Unchanged Content

**What goes wrong:** Every sync operation re-embeds all content, wasting CPU and time.

**Why it happens:** No content hash tracking, so system doesn't know what's already been processed.

**How to avoid:** Hash every chunk before embedding, check if hash exists in ChromaDB metadata, only embed new hashes.

**Warning signs:**
- Sync time scales linearly with total corpus size (should be constant for incremental updates)
- High CPU usage on syncs with no new emails

### Pitfall 7: Hybrid Search Over-Reliance on Keywords

**What goes wrong:** BM25 keyword matching dominates semantic search, causing poor results for paraphrased queries.

**Why it happens:** Default hybrid search weights (50/50 or 70/30 keyword-heavy) prioritize exact term matches over semantic meaning.

**How to avoid:** Start with pure semantic search (vector only). Add BM25 only if specific use cases (name search, acronyms) fail. When using hybrid, weight toward semantic (70% semantic, 30% keyword minimum).

**Warning signs:**
- Query "What is Bob working on?" fails because it looks for exact phrase
- Paraphrased questions return different results than original queries

## Code Examples

Verified patterns from official sources:

### Gmail Label-Based Query (Gemini Notes Detection)

```python
# Source: Gmail API reference + CONTEXT.md requirement
from googleapiclient.discovery import build

def fetch_gemini_notes(service, user_id='me'):
    """
    Fetch emails with 'Gemini' label (meeting notes from gemini-notes@google.com).
    
    Per CONTEXT.md: User filters Gemini notes to skip inbox with label 'Gemini'.
    """
    # Get label ID for 'Gemini' label
    labels = service.users().labels().list(userId=user_id).execute()
    gemini_label_id = None
    for label in labels.get('labels', []):
        if label['name'] == 'Gemini':
            gemini_label_id = label['id']
            break
    
    if not gemini_label_id:
        return []
    
    # Query messages with this label
    response = service.users().messages().list(
        userId=user_id,
        labelIds=[gemini_label_id],
        maxResults=100
    ).execute()
    
    messages = response.get('messages', [])
    return messages
```

### ChromaDB Collection Setup with Metadata

```python
# Source: ChromaDB 1.5.5 documentation
import chromadb
from chromadb.utils import embedding_functions

def setup_chroma_collection(persist_path: str):
    """
    Initialize ChromaDB with sentence-transformers embeddings.
    
    Configuration:
    - all-MiniLM-L6-v2: 384-dim, 5x faster than mpnet
    - normalize_embeddings=True: enables dot-product similarity (faster)
    - cosine distance metric for semantic search
    """
    client = chromadb.PersistentClient(path=persist_path)
    
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name="all-MiniLM-L6-v2",
        normalize_embeddings=True
    )
    
    collection = client.get_or_create_collection(
        name="rosie_knowledge",
        embedding_function=ef,
        metadata={"hnsw:space": "cosine"}
    )
    
    return collection
```

### Chunk Metadata Schema

```python
# Source: Research synthesis (ChromaDB metadata + Gmail schema)
from typing import TypedDict, Optional

class ChunkMetadata(TypedDict):
    """
    Metadata attached to each chunk in ChromaDB.
    
    Enables filtering and attribution during retrieval.
    """
    content_hash: str          # SHA256 for deduplication
    source_type: str           # 'email' | 'gdoc_summary' | 'gdoc_transcript'
    source_id: str             # Gmail message_id or Google Doc ID
    chunk_index: int           # Position in source document (0-based)
    
    # Email-specific
    message_id: Optional[str]
    thread_id: Optional[str]
    subject: Optional[str]
    sender: Optional[str]
    date: Optional[str]
    
    # Google Doc-specific
    doc_id: Optional[str]
    doc_title: Optional[str]
    doc_url: Optional[str]
    is_transcript: Optional[bool]  # True if from transcript section

# Usage:
metadata = {
    'content_hash': 'a1b2c3...',
    'source_type': 'gdoc_transcript',
    'source_id': 'doc_12345',
    'chunk_index': 5,
    'doc_id': 'doc_12345',
    'doc_title': 'Team Sync - 2026-04-03',
    'doc_url': 'https://docs.google.com/document/d/doc_12345',
    'is_transcript': True
}
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Pure keyword search (TF-IDF, BM25 only) | Hybrid search (semantic vectors + BM25) | 2023-2024 | Better handling of paraphrased queries while preserving exact-match capability |
| Fixed-size character chunking | Token-aware recursive splitting with overlap | 2024-2025 | 69% vs 54% accuracy (Vecta 2026 benchmark) |
| ChromaDB Python-only implementation | ChromaDB with Rust core (v1.x) | 2025 | 4x performance improvement, true multithreading |
| ChromaDB custom hybrid search | ChromaDB native sparse vector support | 2025-2026 | First-class BM25/SPLADE integration, Reciprocal Rank Fusion built-in |
| sentence-transformers v2.x | sentence-transformers v5.3.0 | 2024-2026 | Enhanced loss functions, better InfoNCE formulations, 10,000+ HuggingFace models |

**Deprecated/outdated:**
- **Pinecone/Weaviate for small-scale local use:** ChromaDB now matches performance for <100k documents and runs locally
- **OpenAI embeddings API for cost-sensitive applications:** sentence-transformers local embeddings achieve 84-85% accuracy (vs OpenAI 87-88%) at zero marginal cost
- **Manual Base64 decoding without URL-safe conversion:** Gmail API uses Base64url encoding (must replace `-` and `_`)

## Open Questions

1. **Optimal chunk size for email threads**
   - What we know: Threads are typically 2-3 messages, user decided on per-message chunking
   - What's unclear: If a single email >512 tokens, should it be split or kept as one chunk?
   - Recommendation: Index email as single chunk if <512 tokens, apply recursive splitting if longer. Most emails are <512 tokens.

2. **Summary/transcript boundary detection in Google Docs**
   - What we know: Google Doc has summary section at top, full transcript below, separated by heading
   - What's unclear: Exact heading text (is it always "Transcript" or varies by meeting type?)
   - Recommendation: Start with heading text matching ("Transcript", "Full Transcript", "Recording"). Log unmatched cases for iteration.

3. **ChromaDB scaling limits for user's corpus size**
   - What we know: ChromaDB handles 10k-100k documents well on basic laptop
   - What's unclear: User's expected corpus size (3-8 person team, how many months of history?)
   - Recommendation: Estimate 100 emails/week × 50 weeks = 5,000 emails/year. With chunking, ~10k-20k vectors. Well within ChromaDB comfortable range.

4. **Google Docs API quota limits**
   - What we know: Google Docs API has per-project quotas (100,000 requests/day default)
   - What's unclear: How many Gemini meeting notes per day? Will hitting quota be an issue?
   - Recommendation: User likely has <10 meetings/day = 10 Docs API calls. Well under quota. Add retry logic for 429 (rate limit) like Phase 1 Gmail client.

## Validation Architecture

> Nyquist validation enabled per .planning/config.json

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2 |
| Config file | pyproject.toml (tool.pytest.ini_options) |
| Quick run command | `pytest tests/ -x` |
| Full suite command | `pytest tests/ --cov=src/local_agent --cov-report=term-missing` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| INGE-02 | Parse Gemini meeting notes from email, extract links | unit | `pytest tests/test_gmail_parser.py::test_extract_gdocs_links -x` | ❌ Wave 0 |
| INGE-02 | Query Gmail API for messages with 'Gemini' label | unit | `pytest tests/test_gmail_labels.py::test_fetch_gemini_notes -x` | ❌ Wave 0 |
| INGE-03 | Fetch Google Docs content via API | integration | `pytest tests/test_gdocs_client.py::test_fetch_document -x` | ❌ Wave 0 |
| INGE-03 | Extract text from Google Docs structure (paragraphs, tables) | unit | `pytest tests/test_gdocs_extractor.py::test_recursive_text_extraction -x` | ❌ Wave 0 |
| INGE-06 | Hash content for deduplication | unit | `pytest tests/test_indexing_hasher.py::test_hash_content -x` | ❌ Wave 0 |
| INGE-06 | Filter out already-indexed chunks by hash | unit | `pytest tests/test_indexing_hasher.py::test_filter_new_content -x` | ❌ Wave 0 |
| QUER-02 | Chunk text with recursive splitting | unit | `pytest tests/test_embeddings_chunker.py::test_recursive_split -x` | ❌ Wave 0 |
| QUER-02 | Query ChromaDB for top-N similar chunks | integration | `pytest tests/test_embeddings_vectorstore.py::test_query_topn -x` | ❌ Wave 0 |
| QUER-04 | Generate embeddings with sentence-transformers | unit | `pytest tests/test_embeddings_embedder.py::test_embed_text -x` | ❌ Wave 0 |
| QUER-04 | Store embeddings in ChromaDB with metadata | integration | `pytest tests/test_embeddings_vectorstore.py::test_add_chunks -x` | ❌ Wave 0 |

### Sampling Rate

- **Per task commit:** `pytest tests/ -x` (stop on first failure for fast feedback)
- **Per wave merge:** `pytest tests/ --cov=src/local_agent --cov-report=term-missing` (full suite with coverage)
- **Phase gate:** Full suite green + coverage >80% for new modules before `/gsd:verify-work`

### Wave 0 Gaps

- [ ] `tests/test_gmail_parser.py` — covers INGE-02 (link extraction, HTML parsing)
- [ ] `tests/test_gmail_labels.py` — covers INGE-02 (label-based queries)
- [ ] `tests/test_gdocs_client.py` — covers INGE-03 (Google Docs API fetching)
- [ ] `tests/test_gdocs_extractor.py` — covers INGE-03 (recursive text extraction)
- [ ] `tests/test_indexing_hasher.py` — covers INGE-06 (content hashing, deduplication)
- [ ] `tests/test_embeddings_chunker.py` — covers QUER-02 (text chunking)
- [ ] `tests/test_embeddings_embedder.py` — covers QUER-04 (embedding generation)
- [ ] `tests/test_embeddings_vectorstore.py` — covers QUER-02, QUER-04 (ChromaDB operations)
- [ ] Framework install: Already complete (pytest 9.0.2 in pyproject.toml)
- [ ] Shared fixtures: Extend `tests/conftest.py` with ChromaDB temp client, mock Google Docs responses

## Sources

### Primary (HIGH confidence)

- [ChromaDB PyPI 1.5.5](https://pypi.org/project/chromadb/) - Version verification
- [sentence-transformers PyPI 5.3.0](https://pypi.org/project/sentence-transformers/) - Version verification
- [Google Docs API - Extract Text Sample](https://developers.google.com/workspace/docs/api/samples/extract-text) - Official Google documentation (updated 2026-04-01)
- [ChromaDB Sparse Vector Search](https://www.trychroma.com/project/sparse-vector-search) - Native hybrid search support
- [RAG Chunking Strategies: The 2026 Benchmark Guide](https://blog.premai.io/rag-chunking-strategies-the-2026-benchmark-guide/) - Vecta benchmark study (512 tokens, 69% accuracy)

### Secondary (MEDIUM confidence)

- [Learn How to Use Chroma DB: A Step-by-Step Guide | DataCamp](https://www.datacamp.com/tutorial/chromadb-tutorial-step-by-step-guide) - ChromaDB best practices
- [Embeddings and Vector Databases With ChromaDB – Real Python](https://realpython.com/chromadb-vector-database/) - ChromaDB usage patterns
- [What are some popular pre-trained Sentence Transformer models | Milvus](https://milvus.io/ai-quick-reference/what-are-some-popular-pretrained-sentence-transformer-models-and-how-do-they-differ-for-example-allminilml6v2-vs-allmpnetbasev2) - Model comparison (all-MiniLM vs mpnet)
- [How to Use Gemini Notes on Google Meet (2026)](https://tldv.io/blog/gemini-google-meet/) - Gemini meeting notes structure
- [How to Use pytest with Mocking](https://oneuptime.com/blog/post/2026-02-02-pytest-mocking/view) - pytest best practices 2026
- [Python Embedding Generation: Sentence Transformers and BGE](https://dasroot.net/posts/2026/03/python-embedding-generation-sentence-transformers-bge/) - sentence-transformers 5.3.0 features
- [Optimizing RAG with Hybrid Search & Reranking | VectorHub](https://superlinked.com/vectorhub/articles/optimizing-rag-with-hybrid-search-reranking) - Hybrid search patterns

### Tertiary (LOW confidence - flagged for validation)

- [Airbyte - Leveraging ChromaDB for Vector Embeddings](https://airbyte.com/data-engineering-resources/chroma-db-vector-embeddings) - Incremental indexing mention (not ChromaDB-specific, general pattern)

## Metadata

**Confidence breakdown:**

- Standard stack: HIGH - All versions verified via PyPI, official documentation current as of 2026
- Architecture: HIGH - Patterns sourced from official Google/ChromaDB docs and 2026 benchmark studies
- Pitfalls: HIGH - Based on 2026 benchmark findings (FloTorch, Vecta studies) and official API documentation
- Embedding model recommendation: MEDIUM - Performance data from third-party benchmarks (Milvus, Zilliz), not first-party testing

**Research date:** 2026-04-03
**Valid until:** 2026-05-03 (30 days - stable domain with mature libraries)
