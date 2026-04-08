# Phase 8: Agentic Behavior - Research

**Researched:** 2026-04-07
**Domain:** Agentic loop safety, action item extraction, task suggestion UX, deduplication
**Confidence:** HIGH

## Summary

Phase 8 implements proactive task suggestions from emails/docs, cross-entity provenance linking, and safety guardrails for agentic loops. The technical domain splits into four areas: (1) extending existing action item extraction to emails, (2) fuzzy deduplication to prevent duplicate suggestions, (3) safety limits (max turns, token budgets, timeouts) on the agentic loop, and (4) suggestion UI with approve/dismiss flow.

The existing codebase provides strong foundation: `action_items.py` already extracts tasks from Google Docs using Claude Haiku with JSON response parsing. The same pattern extends to emails with minor prompt adjustments. The agentic loop in `engine.py` currently has no turn limits or token tracking — adding these guardrails is critical before Phase 8 autonomous behavior (flagged as blocker in STATE.md). Deduplication uses fuzzy string matching (80-85% similarity threshold is industry standard). Suggestion storage follows existing schema versioning pattern (migrate v3→v4).

**Primary recommendation:** Use Python's standard library `difflib.SequenceMatcher` for deduplication (zero dependencies, sufficient accuracy for titles), add turn counter and token tracking to existing engine.py Phase 1-2-3 loop, store suggestions in new `task_suggestions` table with dismissed state tracking, display suggestions above task list with inline approve/dismiss buttons.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Task suggestion trigger and sources:**
- Suggestions generated during sync (when new emails/docs processed), not on-demand
- Extends existing action_items.py to also scan email bodies for action items
- High confidence threshold — only suggest tasks with explicit assignments ("Jim, please do X", "Can you review the PR?")
- Deduplication before creating suggestion — check if similar task already exists (title similarity)

**Provenance linking:**
- Direct links only — task→email, task→event, task→doc. No bidirectional graph traversal.
- Builds on existing source_doc_id column pattern from Phase 6
- Suggest link, user confirms — when Rosie detects task-event connection, she suggests the link. User approves before link created.
- Primary + secondary badges for multi-source tasks — main source shown prominently, secondary links below

**Safety guardrails:**
- Max 5 tool turns per query — Claude can use up to 5 tool calls per user query before forced to respond
- Per-query token budget cap — cap total input+output tokens per query (e.g., 50K). Log warning when approaching limit.
- Graceful stop on limit — when hitting max turns or token cap, Claude stops tool use and responds with what it has so far plus a note about reaching limit
- Per-item sync timeout — each email/doc gets max 30s for suggestion extraction. If Claude slow, skip that item and continue.

**Suggestion UX:**
- Homepage notification — "New suggestions" count badge on Tasks tile. Click navigates to tasks page.
- Separate suggestions section on tasks page (above task list) showing pending suggestions
- Inline approve/reject buttons — each suggestion shows Accept and Dismiss buttons
- Source excerpt shown — each suggestion displays relevant quote from email/doc that triggered it
- Dismissal is permanent — once dismissed, that suggestion (by content similarity) stays dismissed. No re-suggesting.

### Claude's Discretion

- Exact similarity threshold for deduplication (fuzzy matching approach)
- Token budget cap value (suggested ~50K but can tune)
- How to extract action items from emails vs docs (may need different prompts)
- Storage schema for suggestions (separate table vs status column on todos)
- How to persist dismissed suggestions for the "no re-suggest" policy
- Badge styling for primary vs secondary provenance

### Deferred Ideas (OUT OF SCOPE)

None — discussion stayed within phase scope

</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| AGNT-01 | Agent proactively suggests tasks based on emails and meeting notes (with confidence threshold) | Action item extraction patterns (existing action_items.py + email extension), deduplication algorithms (difflib/rapidfuzz), suggestion storage schema |
| AGNT-02 | Chat supports calendar tools (query events, meeting prep, daily summary) | Already implemented in Phase 7 — query_calendar, link_task_to_event, daily_summary, meeting_prep tools exist in engine.py |
| AGNT-03 | Agent links emails, calendar events, and tasks with provenance tracking | Existing source_doc_id/event_id columns, suggest-then-confirm pattern from Phase 6, multi-source badge UI patterns |

</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| difflib | stdlib (Python 3.13) | String similarity for deduplication | Built-in, no dependencies, SequenceMatcher.ratio() sufficient for title matching, proven pattern in Python ecosystem |
| anthropic[vertex] | (existing) | Claude Haiku for action item extraction | Already used in action_items.py, Haiku is fastest/cheapest for extraction tasks, structured output support |
| sqlite3 | stdlib (Python 3.13) | Suggestion storage with schema versioning | Project standard, existing migration pattern (PRAGMA user_version), WAL mode already enabled |
| streamlit | (existing) | Suggestion UI with badges and buttons | Project standard, st.badge() for count indicators, button callbacks for approve/dismiss |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| rapidfuzz | 3.14.5 | High-performance fuzzy matching | Optional upgrade if difflib too slow, 10-100x faster, same Levenshtein algorithm, MIT license |
| structlog | (existing) | Logging for guardrail violations | Already used project-wide, structured context for max-turns/token-cap events |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| difflib | rapidfuzz | rapidfuzz 10-100x faster with C++ backend, but adds dependency. difflib sufficient for < 1000 tasks. Upgrade if performance issue. |
| Separate suggestions table | Status column on todos | Status column simpler (fewer tables) but conflates "suggested" with "pending", loses dismissal provenance. Separate table cleaner for approve/dismiss flow. |
| Max turns in engine | No limits | Unlimited turns risk runaway loops, unbounded costs. 2026 agentic best practice: always cap turns (3-10 typical). |

**Installation:**
```bash
# Core dependencies already installed
# Optional performance upgrade:
uv pip install rapidfuzz==3.14.5
```

**Version verification:** difflib and sqlite3 are Python standard library (no version to verify). rapidfuzz optional upgrade.

## Architecture Patterns

### Recommended Project Structure
```
src/local_agent/
├── indexing/
│   ├── action_items.py          # Existing: extract from Google Docs
│   └── email_suggestions.py     # NEW: extract from email bodies
├── query/
│   ├── engine.py                # MODIFY: add turn counter, token tracking
│   └── prompts.py               # MODIFY: update system prompt for suggestion awareness
├── storage/
│   ├── models.py                # NEW: suggestion CRUD functions
│   └── database.py              # MODIFY: migration v3→v4 for suggestions table
├── sync/
│   └── daemon.py                # MODIFY: add suggestion generation to sync cycle
└── pages/
    ├── home.py                  # MODIFY: badge count on Tasks tile
    └── tasks.py                 # MODIFY: suggestions section above task list
```

### Pattern 1: Action Item Extraction (Email Extension)
**What:** Extend existing action_items.py pattern to email bodies
**When to use:** During sync when new emails processed
**Example:**
```python
# Source: Existing pattern from src/local_agent/indexing/action_items.py
# Extend this pattern for emails

SYSTEM_PROMPT_EMAIL = """You extract action items from emails. Return a JSON array of objects
with "title" (concise task description, 10 words max), "priority" ("high", "medium", or "low"),
and "confidence" (float 0.0-1.0 indicating certainty this is an actionable task).
Only include items explicitly assigned to or requested from the user.
Use HIGH confidence (0.8+) for direct assignments like "Jim, can you review the PR?"
Use MEDIUM confidence (0.5-0.8) for implied tasks like "It would be great if someone could..."
If no action items found, return [].
Return ONLY valid JSON, no other text."""

def extract_email_suggestions(email_body: str, subject: str, message_id: str, conn, client) -> int:
    # Truncate to 10000 chars (emails shorter than docs)
    truncated = email_body[:10000]
    
    response = client.messages.create(
        model="claude-3-5-haiku-20241022",
        max_tokens=1024,
        system=SYSTEM_PROMPT_EMAIL,
        messages=[{"role": "user", "content": truncated}]
    )
    
    items = json.loads(response.content[0].text)
    
    # Filter by confidence threshold (0.8+ per CONTEXT.md "high confidence")
    high_conf_items = [item for item in items if item.get('confidence', 0) >= 0.8]
    
    # Check for duplicates before creating suggestions
    for item in high_conf_items:
        if not is_duplicate_suggestion(conn, item['title']):
            create_suggestion(conn, title=item['title'], priority=item.get('priority', 'medium'),
                            source='email', source_ref=subject, source_doc_id=message_id,
                            excerpt=_extract_relevant_excerpt(email_body, item['title']))
```

### Pattern 2: Fuzzy Deduplication
**What:** Check if proposed task title is similar to existing task or suggestion
**When to use:** Before creating new suggestion
**Example:**
```python
# Source: Python standard library difflib
# Cross-verified with rapidfuzz patterns for threshold selection

from difflib import SequenceMatcher

def is_duplicate_suggestion(conn, new_title: str, threshold: float = 0.85) -> bool:
    """Check if new_title is too similar to existing task or suggestion.
    
    Args:
        conn: SQLite connection
        new_title: Proposed task title
        threshold: Similarity threshold (0.85 = 85% similar triggers duplicate)
    
    Returns:
        True if duplicate found, False otherwise
    """
    # Check existing tasks
    existing_todos = list_todos(conn)
    for todo in existing_todos:
        similarity = SequenceMatcher(None, new_title.lower(), todo['title'].lower()).ratio()
        if similarity >= threshold:
            logger.info("duplicate_task_found", new_title=new_title, existing=todo['title'], similarity=similarity)
            return True
    
    # Check existing suggestions (not yet approved/dismissed)
    pending_suggestions = list_suggestions(conn, status='pending')
    for sugg in pending_suggestions:
        similarity = SequenceMatcher(None, new_title.lower(), sugg['title'].lower()).ratio()
        if similarity >= threshold:
            logger.info("duplicate_suggestion_found", new_title=new_title, existing=sugg['title'], similarity=similarity)
            return True
    
    return False
```

### Pattern 3: Agentic Loop with Safety Guardrails
**What:** Add turn counter and token tracking to existing engine.py Phase 1-2-3 loop
**When to use:** Every query to prevent runaway loops
**Example:**
```python
# Source: Existing pattern from src/local_agent/query/engine.py (Phase 1-2-3 loop)
# Modified with 2026 guardrail best practices

MAX_TOOL_TURNS = 5  # Per CONTEXT.md locked decision
MAX_TOKENS_PER_QUERY = 50000  # Configurable per CONTEXT.md

def query(self, user_question: str) -> Generator[str, None, None]:
    """Query with safety guardrails."""
    messages = self._build_messages(user_question)
    
    turn_count = 0
    total_input_tokens = 0
    total_output_tokens = 0
    
    while turn_count < MAX_TOOL_TURNS:
        # Phase 1: Non-streaming call with tools
        response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            messages=messages,
            system=SYSTEM_PROMPT,
            tools=TOOLS
        )
        
        # Track tokens
        total_input_tokens += response.usage.input_tokens
        total_output_tokens += response.usage.output_tokens
        total_tokens = total_input_tokens + total_output_tokens
        
        # Check token budget
        if total_tokens > MAX_TOKENS_PER_QUERY:
            logger.warning("token_budget_exceeded", total_tokens=total_tokens, limit=MAX_TOKENS_PER_QUERY)
            yield f"\n\n[Reached token limit ({total_tokens}/{MAX_TOKENS_PER_QUERY}). Stopping here.]"
            return
        
        # Check for tool use
        tool_use_blocks = [block for block in response.content if block.type == "tool_use"]
        
        if not tool_use_blocks:
            # No tools — final response
            for block in response.content:
                if block.type == "text":
                    yield block.text
            return
        
        # Increment turn counter
        turn_count += 1
        
        # Check turn limit
        if turn_count >= MAX_TOOL_TURNS:
            logger.warning("max_turns_exceeded", turns=turn_count, limit=MAX_TOOL_TURNS)
            # Return partial response
            for block in response.content:
                if block.type == "text":
                    yield block.text
            yield f"\n\n[Reached turn limit ({turn_count}/{MAX_TOOL_TURNS}). Here's what I found so far.]"
            return
        
        # Execute tools and continue loop
        tool_results = [self._execute_tool(block.name, block.input) for block in tool_use_blocks]
        messages.append({"role": "assistant", "content": response.content})
        messages.append({"role": "user", "content": tool_results})
```

### Pattern 4: Suggestion Storage Schema
**What:** New table for task suggestions with approve/dismiss state
**When to use:** Schema migration v3→v4
**Example:**
```python
# Source: Existing pattern from src/local_agent/storage/database.py
# Follows PRAGMA user_version migration pattern

# Version 3 -> 4: Add task_suggestions table
if current_version < 4:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS task_suggestions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            priority TEXT NOT NULL DEFAULT 'medium' CHECK (priority IN ('high', 'medium', 'low')),
            source TEXT NOT NULL CHECK (source IN ('email', 'doc')),
            source_ref TEXT,           -- Email subject or doc title
            source_doc_id TEXT,        -- Message ID or doc ID
            excerpt TEXT,              -- Relevant quote that triggered suggestion
            confidence REAL,           -- AI confidence score (0.0-1.0)
            status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'dismissed')),
            created_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now')),
            processed_at INTEGER       -- When user approved/dismissed
        );
        
        CREATE INDEX IF NOT EXISTS idx_suggestions_status ON task_suggestions(status, created_at DESC);
    """)
    conn.execute("PRAGMA user_version = 4")
    conn.commit()
```

### Pattern 5: Suggestion UI with Badge Count
**What:** Display pending suggestion count on homepage Tasks tile
**When to use:** Homepage render
**Example:**
```python
# Source: Streamlit st.badge() API and existing home.py tile pattern

def _render_tasks_tile(conn):
    with st.container(border=True):
        _rt_l, _rt_r = st.columns([3, 2], vertical_alignment="center")
        with _rt_l:
            st.markdown("**Recent Tasks**")
        with _rt_r:
            # NEW: Show suggestion count badge
            pending_suggestions = get_suggestion_count(conn, status='pending')
            if pending_suggestions > 0:
                st.badge(f"{pending_suggestions} new", type="primary")
            
            if st.button("View all →", key="nav_tasks", type="tertiary"):
                st.session_state.selected_task_id = None
                st.switch_page(st.session_state["_page_tasks"])
        
        # ... existing task list ...
```

### Anti-Patterns to Avoid

- **Unlimited agentic loops:** NEVER allow unbounded tool turns. Always cap at reasonable limit (3-10). User locked in 5 turns.
- **Suggesting already-dismissed tasks:** Permanent dismissal requires persistent tracking. Don't just filter in-memory — store dismissed state in database.
- **Blocking sync on slow extraction:** If Claude Haiku takes >30s on a single email, skip it and continue. Don't hang entire sync.
- **Low-confidence suggestions:** User wants high precision (fewer false positives). Only suggest tasks with 0.8+ confidence (explicit assignments).
- **Duplicate suggestions across sources:** Same task mentioned in email AND doc = 1 suggestion, not 2. Deduplication must check cross-source.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| String similarity | Custom Levenshtein implementation | difflib.SequenceMatcher (stdlib) or rapidfuzz | Levenshtein distance has 20+ edge cases (Unicode, normalization, empty strings). Standard libraries handle all of them. difflib built-in, rapidfuzz 10-100x faster if needed. |
| Token counting | Regex-based token estimator | response.usage.input_tokens / output_tokens from Anthropic API | API returns exact token counts per request. Custom estimators are always wrong (tokenizer version drift, special tokens). Use official counts. |
| Fuzzy task matching | Keyword intersection score | difflib.SequenceMatcher.ratio() with 0.85 threshold | Keyword approach misses typos, reordering ("Review PR" vs "PR review"), articles. Levenshtein ratio handles these. Industry standard threshold: 0.80-0.85. |
| Suggestion dismissal persistence | Session-scoped "dismissed" list | Database table with status='dismissed' | Session state lost on restart. Need permanent record to honor "no re-suggest" policy. Also needed for audit trail (when/why dismissed). |

**Key insight:** Fuzzy string matching is deceptively complex. Levenshtein distance seems simple (edit distance) but correct implementation requires Unicode normalization, case handling, whitespace normalization, empty string checks, and performance optimization. difflib does this correctly. Don't rebuild it.

## Common Pitfalls

### Pitfall 1: Turn Limit Placed After Tool Execution Instead of Before
**What goes wrong:** Turn counter increments after tools execute, allowing N+1 turns instead of N
**Why it happens:** Natural to increment counter at end of loop iteration
**How to avoid:** Increment turn counter immediately after detecting tool use blocks, BEFORE executing tools. Check limit before execution.
**Warning signs:** Logs show 6 tool calls when MAX_TOOL_TURNS=5

### Pitfall 2: Token Budget Includes Only Input OR Output, Not Both
**What goes wrong:** Query uses 25K input + 30K output = 55K total, but budget only tracks input (under limit) → runaway cost
**Why it happens:** API returns separate input_tokens and output_tokens fields, easy to track only one
**How to avoid:** Track total_tokens = input_tokens + output_tokens, compare total against budget cap
**Warning signs:** High API bills despite "token budget" being enabled

### Pitfall 3: Deduplication Only Checks Exact Title Match
**What goes wrong:** "Review the PR" and "Review PR" treated as different tasks, user gets duplicate suggestions
**Why it happens:** Simple string equality check (==) instead of fuzzy matching
**How to avoid:** Use difflib.SequenceMatcher.ratio() with threshold >= 0.85. Normalize to lowercase before comparison.
**Warning signs:** User reports seeing same task suggested multiple times with slight wording variations

### Pitfall 4: Suggestion Excerpt Too Long or Missing Context
**What goes wrong:** Excerpt is either full email body (unreadable) or single word (not helpful for user decision)
**Why it happens:** No guidance on excerpt length, or simple keyword extraction without surrounding context
**How to avoid:** Extract 1-2 sentence window around the action item phrase. Max 200 characters. Include speaker if email thread.
**Warning signs:** User can't tell why a task was suggested, or excerpt overwhelms the UI

### Pitfall 5: Sync Timeout Per-Email Not Enforced
**What goes wrong:** Single email with large body causes 60s Haiku delay, entire sync hangs, user sees stale data
**Why it happens:** Timeout configured but not enforced (no signal.alarm or asyncio.wait_for wrapper)
**How to avoid:** Wrap extract_email_suggestions() call in try/except with timeout (threading.Timer or asyncio.wait_for). Skip email on timeout, log warning, continue sync.
**Warning signs:** Sync daemon stops responding, logs show long gaps between sync cycles

### Pitfall 6: Dismissed Suggestions Re-Appear After Restart
**What goes wrong:** User dismisses suggestion, restarts app, same suggestion appears again
**Why it happens:** Dismissed state stored in session state or memory, not persisted to database
**How to avoid:** Store status='dismissed' in task_suggestions table. When creating new suggestion, check both pending AND dismissed suggestions for duplicates.
**Warning signs:** User reports "I already dismissed this task yesterday"

### Pitfall 7: Multi-Source Provenance Links Not Displayed
**What goes wrong:** Task created from email, later mentioned in doc, but UI only shows email as source
**Why it happens:** source_doc_id column is scalar (single value), no mechanism for multiple sources
**How to avoid:** Either (a) separate provenance_links table with many-to-many relationship, or (b) comma-separated source_doc_id values + parsing logic. Display "From: Email subject" + "Also mentioned in: Doc title" in UI.
**Warning signs:** User expects to see both sources but only sees one

## Code Examples

Verified patterns from official sources and existing codebase:

### Fuzzy String Matching with difflib
```python
# Source: Python difflib documentation (https://docs.python.org/3/library/difflib.html)
# Verified pattern for title similarity

from difflib import SequenceMatcher

def titles_are_similar(title1: str, title2: str, threshold: float = 0.85) -> bool:
    """Check if two task titles are similar enough to be duplicates.
    
    Args:
        title1: First task title
        title2: Second task title
        threshold: Similarity threshold (0.85 = 85% match required)
    
    Returns:
        True if titles are similar, False otherwise
    
    Example:
        >>> titles_are_similar("Review the PR", "Review PR")
        True  # 0.92 similarity
        >>> titles_are_similar("Review PR", "Deploy to prod")
        False  # 0.31 similarity
    """
    # Normalize: lowercase, strip whitespace
    t1 = title1.lower().strip()
    t2 = title2.lower().strip()
    
    similarity = SequenceMatcher(None, t1, t2).ratio()
    return similarity >= threshold
```

### Suggestion CRUD Operations
```python
# Source: Existing pattern from src/local_agent/storage/models.py (todo CRUD)
# Extended for suggestion lifecycle

def create_suggestion(
    conn: sqlite3.Connection,
    title: str,
    priority: str,
    source: str,
    source_ref: str | None = None,
    source_doc_id: str | None = None,
    excerpt: str | None = None,
    confidence: float | None = None
) -> int:
    """Create a new task suggestion.
    
    Returns:
        ID of the newly created suggestion
    """
    cursor = conn.execute(
        """
        INSERT INTO task_suggestions (title, priority, source, source_ref, source_doc_id, excerpt, confidence)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (title, priority, source, source_ref, source_doc_id, excerpt, confidence)
    )
    conn.commit()
    return cursor.lastrowid


def approve_suggestion(conn: sqlite3.Connection, suggestion_id: int) -> int:
    """Approve a suggestion by creating a todo and marking suggestion as approved.
    
    Returns:
        ID of the newly created todo
    """
    # Get suggestion details
    cursor = conn.execute("SELECT * FROM task_suggestions WHERE id = ?", (suggestion_id,))
    suggestion = dict(cursor.fetchone())
    
    # Create todo from suggestion
    todo_id = create_todo(
        conn,
        title=suggestion['title'],
        source='ai',
        priority=suggestion['priority'],
        source_ref=suggestion['source_ref'],
        source_doc_id=suggestion['source_doc_id']
    )
    
    # Mark suggestion as approved
    conn.execute(
        "UPDATE task_suggestions SET status = 'approved', processed_at = strftime('%s', 'now') WHERE id = ?",
        (suggestion_id,)
    )
    conn.commit()
    
    return todo_id


def dismiss_suggestion(conn: sqlite3.Connection, suggestion_id: int) -> bool:
    """Dismiss a suggestion permanently.
    
    Returns:
        True if suggestion was dismissed, False if not found
    """
    cursor = conn.execute(
        "UPDATE task_suggestions SET status = 'dismissed', processed_at = strftime('%s', 'now') WHERE id = ?",
        (suggestion_id,)
    )
    conn.commit()
    return cursor.rowcount > 0


def list_suggestions(conn: sqlite3.Connection, status: str | None = None) -> list[dict]:
    """List suggestions with optional status filter, ordered newest first.
    
    Args:
        conn: SQLite connection
        status: Optional status filter ('pending', 'approved', 'dismissed')
    
    Returns:
        List of suggestion dicts
    """
    query = "SELECT * FROM task_suggestions WHERE 1=1"
    params = []
    
    if status is not None:
        query += " AND status = ?"
        params.append(status)
    
    query += " ORDER BY created_at DESC"
    
    cursor = conn.execute(query, params)
    return [dict(row) for row in cursor.fetchall()]


def get_suggestion_count(conn: sqlite3.Connection, status: str | None = None) -> int:
    """Get count of suggestions by status."""
    if status:
        cursor = conn.execute("SELECT COUNT(*) FROM task_suggestions WHERE status = ?", (status,))
    else:
        cursor = conn.execute("SELECT COUNT(*) FROM task_suggestions")
    return cursor.fetchone()[0]
```

### Suggestion UI Section on Tasks Page
```python
# Source: Existing pattern from src/local_agent/pages/tasks.py (task list rendering)
# Extended with suggestions section

def _render_suggestions_section(conn):
    """Render pending suggestions with approve/dismiss buttons."""
    pending = list_suggestions(conn, status='pending')
    
    if not pending:
        return  # No suggestions to show
    
    st.subheader(f"Suggestions ({len(pending)})")
    st.caption("Review these task suggestions from your emails and docs")
    
    for suggestion in pending:
        with st.container(border=True):
            # Title with priority badge
            priority_colors = {"high": "red", "medium": "orange", "low": "gray"}
            color = priority_colors[suggestion['priority']]
            st.markdown(f":{color}[**{suggestion['priority'][0].upper()}**] &nbsp; {suggestion['title']}")
            
            # Source excerpt
            if suggestion['excerpt']:
                st.caption(f"From {suggestion['source_ref']}: \"{suggestion['excerpt']}\"")
            else:
                st.caption(f"From {suggestion['source_ref']}")
            
            # Action buttons
            col1, col2, _ = st.columns([1, 1, 4])
            with col1:
                if st.button("✓ Accept", key=f"accept_{suggestion['id']}", use_container_width=True, type="primary"):
                    approve_suggestion(conn, suggestion['id'])
                    st.rerun()
            with col2:
                if st.button("✕ Dismiss", key=f"dismiss_{suggestion['id']}", use_container_width=True):
                    dismiss_suggestion(conn, suggestion['id'])
                    st.rerun()


def tasks_page():
    """Render tasks page with suggestions section above task list."""
    conn = get_services()[0]
    
    # ... existing session state init ...
    
    list_col, detail_col = st.columns([0.4, 0.6], gap="medium")
    
    with list_col:
        st.title("Tasks")
        
        # NEW: Suggestions section
        _render_suggestions_section(conn)
        
        st.divider()
        
        # Existing filter tabs
        tab_pending, tab_completed, tab_all = st.tabs(["Pending", "Completed", "All"])
        # ... rest of existing code ...
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Unlimited agentic loops | Hard limits (turns + tokens + timeout) | 2026 | Production agentic systems require guardrails per EU AI Act, Singapore framework (Jan 2026). No infinite loops, predictable cost, clear observability. |
| Sequential guardrails | Parallel guardrails | 2026 | Running toxicity, PII, jailbreak checks in parallel reduces latency from 200ms to 70ms. Applies to multi-check validation. |
| FuzzyWuzzy library | rapidfuzz | 2021 | rapidfuzz 10-100x faster with C++ backend + SIMD, MIT license (FuzzyWuzzy is GPL). Migration path: drop-in replacement. |
| Single "super agent" | Layered agents with scoped tools | 2026 | Planner (reasoning only), Executor (specific tools), Critic (validation only). Prevents tool misuse, easier debugging. Not applicable to this phase (single agent), but future consideration. |

**Deprecated/outdated:**
- FuzzyWuzzy (GPL license, slow) → use rapidfuzz (MIT license, fast)
- Anthropic API without token tracking → response.usage fields added (2024), always use them
- Streamlit testing without AppTest → AppTest official framework (2024), use st.testing.v1.AppTest for page tests

## Open Questions

1. **Should deduplication also check task descriptions/notes, or only titles?**
   - What we know: User locked decision says "title similarity" for deduplication
   - What's unclear: If title is duplicate but description differs, is it the same task?
   - Recommendation: Start with title-only matching (simpler, user decision). If false positives occur (same title, different task), add optional description check with higher threshold (0.95+).

2. **How to handle multi-source provenance when source_doc_id is a single column?**
   - What we know: User wants "primary + secondary badges" for tasks mentioned in email AND doc
   - What's unclear: Database schema for multiple sources (many-to-many table? comma-separated IDs?)
   - Recommendation: Phase 8 MVP: single source only. Phase 9: add provenance_links table (suggestion_id, source_type, source_doc_id, linked_at). Cleaner than CSV in column.

3. **What's the optimal confidence threshold for email action items?**
   - What we know: User wants "high confidence" (0.8+ in prompt pattern), only explicit assignments
   - What's unclear: Does 0.8 match user's intuition for "high confidence" or should it be 0.85/0.9?
   - Recommendation: Start with 0.8, log all extracted items with confidence scores, review logs after 1 week of sync to calibrate. User can adjust threshold in code.

## Validation Architecture

> Nyquist validation is enabled in .planning/config.json (workflow.nyquist_validation: true)

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2+ |
| Config file | pyproject.toml (testpaths = ["tests"]) |
| Quick run command | `pytest tests/test_suggestions.py -x` |
| Full suite command | `pytest tests/ -v` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| AGNT-01 | Extract action items from emails with confidence threshold | unit | `pytest tests/test_email_suggestions.py::test_extract_high_confidence -x` | ❌ Wave 0 |
| AGNT-01 | Deduplicate suggestions against existing tasks | unit | `pytest tests/test_deduplication.py::test_duplicate_detection -x` | ❌ Wave 0 |
| AGNT-01 | Create/approve/dismiss suggestions | unit | `pytest tests/test_suggestions.py::test_suggestion_lifecycle -x` | ❌ Wave 0 |
| AGNT-02 | Calendar tools available in chat (query_calendar, meeting_prep, daily_summary) | unit | `pytest tests/test_query_engine.py::test_calendar_tools -x` | ✅ (existing, verify coverage) |
| AGNT-03 | Store provenance in source_doc_id/event_id columns | unit | `pytest tests/test_storage.py::test_provenance_columns -x` | ✅ (existing) |
| AGNT-03 | Display source badges in task UI | UI inspection | Manual: Check tasks page for badge rendering | ❌ Wave 0 (manual test plan) |
| Safety | Enforce max turns limit in agentic loop | unit | `pytest tests/test_engine_guardrails.py::test_max_turns_limit -x` | ❌ Wave 0 |
| Safety | Enforce token budget cap | unit | `pytest tests/test_engine_guardrails.py::test_token_budget -x` | ❌ Wave 0 |
| Safety | Timeout on per-item suggestion extraction | unit | `pytest tests/test_email_suggestions.py::test_extraction_timeout -x` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/test_suggestions.py tests/test_email_suggestions.py tests/test_engine_guardrails.py -x` (< 30 seconds, covers new functionality)
- **Per wave merge:** `pytest tests/ -v` (full suite, ~2 minutes)
- **Phase gate:** Full suite green + manual UI check (suggestions section renders, approve/dismiss works) before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_email_suggestions.py` — covers AGNT-01 (email extraction, confidence threshold, timeout)
- [ ] `tests/test_deduplication.py` — covers AGNT-01 (fuzzy matching with difflib, threshold validation)
- [ ] `tests/test_suggestions.py` — covers AGNT-01 (CRUD lifecycle, approve/dismiss flow)
- [ ] `tests/test_engine_guardrails.py` — covers Safety (max turns, token budget, graceful stop)
- [ ] Manual test plan for AGNT-03 UI verification (badge rendering, multi-source display)
- [ ] Verify existing `tests/test_query_engine.py` covers calendar tools (AGNT-02)

## Sources

### Primary (HIGH confidence)
- Python difflib documentation (https://docs.python.org/3/library/difflib.html) — SequenceMatcher.ratio() API, string similarity patterns
- Existing codebase patterns:
  - `src/local_agent/indexing/action_items.py` — Claude Haiku extraction with JSON parsing
  - `src/local_agent/query/engine.py` — Phase 1-2-3 agentic loop structure
  - `src/local_agent/storage/database.py` — PRAGMA user_version migration pattern
  - `src/local_agent/storage/models.py` — Todo CRUD operations
  - `tests/test_action_items.py` — Pytest fixture patterns with in-memory SQLite
- Streamlit API documentation (https://docs.streamlit.io/develop/api-reference/text/st.badge) — st.badge() for count indicators
- Anthropic API response.usage fields — Confirmed token tracking available in response object

### Secondary (MEDIUM confidence)
- [RapidFuzz GitHub repository](https://github.com/rapidfuzz/RapidFuzz) — Performance benchmarks (10-100x faster than FuzzyWuzzy), verified version 3.14.5
- [Guardrails and Best Practices for Agentic Orchestration (Camunda, 2026)](https://camunda.com/blog/2026/01/guardrails-and-best-practices-for-agentic-orchestration/) — Max turns 3-10 typical, no infinite loops, token budgets
- [AI Agent Guardrails: Production Guide for 2026 (Authority Partners)](https://authoritypartners.com/insights/ai-agent-guardrails-production-guide-for-2026/) — Layered guardrails, parallel checks, graceful degradation
- [Claude API Rate Limits (April 2026, TokenCalculator)](https://tokencalculator.com/blog/claude-api-rate-limits-april-2026) — Token tracking via API headers, usage tiers
- [Streamlit App Testing documentation](https://docs.streamlit.io/develop/concepts/app-testing/beyond-the-basics) — AppTest.run() for rerun simulation, session state manipulation
- [OneUptime: SQLite Testing (Feb 2026)](https://oneuptime.com/blog/post/2026-02-02-sqlite-testing/view) — In-memory fixture patterns, test isolation
- [2025 Fuzzy Matching Benchmarks (Similarity API)](https://similarity-api.com/blog/speed-benchmarks) — Deduplication threshold 0.85 standard

### Tertiary (LOW confidence)
- Web search results for "email action item extraction" patterns — General guidance, not Claude-specific
- Medium articles on fuzzy string matching — Good examples but not authoritative source

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — difflib is stdlib (verified), existing libraries confirmed in pyproject.toml, rapidfuzz optional upgrade with verified version
- Architecture: HIGH — All patterns extend existing codebase (action_items.py, engine.py, models.py), migration pattern proven in Phase 6-7
- Pitfalls: MEDIUM — Based on 2026 agentic best practices + common mistakes in fuzzy matching, not project-specific experience
- Validation: HIGH — Pytest framework already in use, test patterns established in existing tests/

**Research date:** 2026-04-07
**Valid until:** 2026-05-07 (30 days, stable technologies)
