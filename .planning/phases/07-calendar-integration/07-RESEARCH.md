# Phase 7: Calendar Integration - Research

**Researched:** 2026-04-06
**Domain:** Google Calendar API integration, OAuth scope management, weekly calendar UI, RAG embedding for events
**Confidence:** MEDIUM-HIGH

## Summary

Phase 7 integrates Google Calendar read-only access into the local agent, displaying events on a redesigned homepage tile and dedicated weekly calendar page, with RAG search capabilities and task-calendar linking. The core challenge is balancing live API queries (for display freshness) with ChromaDB RAG embedding (for semantic search), while handling OAuth scope upgrades gracefully and implementing a 410 error recovery pattern for sync token invalidation.

**Primary recommendation:** Use Google Calendar API's incremental sync pattern with `syncToken` for RAG embedding updates, live API queries for homepage/calendar page display (7-day lookahead), and implement 410 Gone error handling with automatic full re-sync. Upgrade OAuth scope by detecting missing `calendar.readonly` on startup and showing non-blocking banner prompting re-authentication.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Homepage layout redesign:**
- Full-width Quick Ask on top row (currently shares row with Tasks)
- Calendar tile (2/3 width) + Tasks tile (1/3 width) in row below
- Stat cards row stays above as-is
- Calendar tile shows today's remaining events with time + title + duration per row
- Empty state: "All clear! Next: Tomorrow 9:00 [Event Title]"
- Calendar tile header has "View all →" link to dedicated calendar page

**Dedicated calendar page:**
- Weekly grid view — day columns with time slots, like Google Calendar's week view
- New page added to st.navigation: Home, Chat, Tasks, Calendar, Settings
- Events displayed in grid cells with title and duration

**Data strategy — live API + RAG cache:**
- No local SQLite table for events — homepage and calendar page fetch live from Google Calendar API
- ChromaDB embedding for RAG — events synced into vector store for semantic search
- RAG sync runs during regular daemon sync cycle (same as email indexing)
- 7-day lookahead window for API queries
- This keeps display always fresh while enabling "meetings about the redesign" style queries

**OAuth scope upgrade:**
- Add `https://www.googleapis.com/auth/calendar.readonly` to SCOPES
- Auto-detect + prompt: on startup, detect missing Calendar scope in existing token
- Show non-blocking banner: "Calendar features require re-authentication" with button
- Rest of app works without calendar until re-auth completes
- After re-auth, calendar features activate automatically

**Task-calendar linking:**
- Both manual + AI-suggested link creation
- Manual: "Link to event" button in task detail panel reveals dropdown of upcoming events (next 7 days)
- AI-suggested: Rosie suggests links when creating tasks from emails/meetings
- Linked event display in task detail: event title + time only (minimal)
- Linked events are clickable — open Google Calendar event in new browser tab
- Store link as event_id reference on the todo record

**Chat tools (4 new tools):**
- query_calendar — "what meetings this week?", "when is my next 1:1 with Bob?"
- link_task_to_event — "link task 5 to my 2pm meeting"
- daily_summary — "what's my day look like?" — today's events + pending tasks
- meeting_prep — "prep me for my 2pm meeting" — shows attendees, recent emails from attendees, linked tasks
- Tools follow existing pattern in query/engine.py (TOOLS list + `_execute_tool` dispatch)

### Claude's Discretion

- RAG embedding strategy for calendar events (text chunking approach, metadata fields)
- Weekly grid view implementation details (CSS/HTML approach within Streamlit)
- Calendar API error handling patterns (rate limits, 410 errors)
- How to match AI-suggested event links (heuristic for connecting emails to meetings)
- Responsive behavior of calendar tile on narrow screens (stack vertically)

### Deferred Ideas (OUT OF SCOPE)

None — discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| CALC-01 | Agent syncs Google Calendar events into local storage | Incremental sync with syncToken (for RAG), live API queries (for display) — § Standard Stack, § Architecture Patterns |
| CALC-02 | Homepage displays upcoming events in calendar tile (next 3-5 events) | Live API events.list with timeMin=today, singleEvents=true, maxResults=5 — § Code Examples |
| CALC-03 | Tasks can be linked to calendar events showing meeting context | Schema migration adds event_id column to todos, API provides attendees/description — § Don't Hand-Roll |
| CALC-04 | Calendar events searchable via RAG queries | ChromaDB metadata filtering with attendees/title/description embeddings — § Architecture Patterns |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| google-api-python-client | 2.154.0 | Google Calendar API v3 access | Official Google library, handles auth, pagination, incremental sync |
| google-auth-oauthlib | 1.2.1 | OAuth2 flow for Calendar scope | Already in use for Gmail/Docs, supports scope upgrade via re-auth |
| google-auth | 2.47.0 | Credentials management, scope detection | Provides `credentials.scopes` and `has_scopes()` for scope checking |

**Version verification (2026-04-06):**
```bash
# Verified current versions via pip index
google-api-python-client==2.154.0  # Published 2024-10-31
google-auth-oauthlib==1.2.1        # Published 2023-12-13
google-auth==2.47.0                # Published 2024-10-09
```

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| streamlit-calendar | 0.8.0 | FullCalendar.js wrapper for Streamlit | Alternative to custom CSS grid — pre-built weekly/monthly views with callbacks |
| tenacity | 9.1.0 | Retry with exponential backoff | Already in use — apply to Calendar API rate limit handling (429/500 errors) |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Live API queries | Local SQLite event cache | SQLite gives offline access but adds sync complexity and staleness risk — user chose freshness |
| Custom CSS grid | streamlit-calendar component | Component is feature-rich but adds dependency and reduces layout control — custom CSS matches existing tile style |
| Incremental sync (syncToken) | updatedMin time-based sync | updatedMin can hit "updatedMinTooLongAgo" 410 error, syncToken is more reliable for incremental sync |

**Installation:**
```bash
# No new packages needed — google-api-python-client already installed
# Optional if choosing pre-built component:
uv add streamlit-calendar
```

## Architecture Patterns

### Recommended Project Structure
```
src/local_agent/
├── calendar/
│   ├── __init__.py
│   ├── client.py           # Calendar API client (list_events, get_event_details)
│   ├── sync.py             # Incremental sync with syncToken for RAG embedding
│   └── formatter.py        # Format events for RAG embedding text
├── pages/
│   ├── home.py             # Restructure: full-width Quick Ask, Calendar (2/3) + Tasks (1/3)
│   ├── calendar.py         # NEW: Weekly grid view page
│   └── tasks.py            # Add event linking UI to task detail panel
├── auth/
│   └── oauth.py            # Add calendar.readonly scope, scope detection logic
├── storage/
│   ├── database.py         # Migration v2→v3: add event_id column to todos
│   └── models.py           # Add event_id param to create_todo/update_todo
└── query/
    └── engine.py           # Add 4 calendar tools to TOOLS list
```

### Pattern 1: Incremental Sync with syncToken (for RAG)
**What:** Google Calendar API provides `syncToken` in list responses to fetch only changed events since last sync.
**When to use:** RAG embedding updates during daemon sync cycle — minimizes API calls and bandwidth.
**Example:**
```python
# Source: https://developers.google.com/workspace/calendar/api/guides/sync
def sync_calendar_for_rag(service, sync_token=None):
    """Incremental sync for ChromaDB embedding — returns (events, new_sync_token)."""
    params = {'calendarId': 'primary', 'maxResults': 2500}
    if sync_token:
        params['syncToken'] = sync_token
    else:
        # Full sync on first run — no timeMin/timeMax to get all events
        params['singleEvents'] = True
    
    all_events = []
    page_token = None
    
    while True:
        if page_token:
            params['pageToken'] = page_token
        
        try:
            response = service.events().list(**params).execute()
        except HttpError as e:
            if e.resp.status == 410:
                # Sync token invalid — trigger full re-sync
                logger.warning("sync_token_invalid_full_resync_required")
                return sync_calendar_for_rag(service, sync_token=None)
            raise
        
        all_events.extend(response.get('items', []))
        
        page_token = response.get('nextPageToken')
        if not page_token:
            # Final page — store nextSyncToken for next sync
            return all_events, response.get('nextSyncToken')
```

### Pattern 2: Live API Query for Display (homepage/calendar page)
**What:** Query events for 7-day lookahead with `timeMin`/`timeMax` and `singleEvents=true` to expand recurring events.
**When to use:** Homepage calendar tile, dedicated calendar page — always fresh, no staleness.
**Example:**
```python
# Source: https://developers.google.com/calendar/api/v3/reference/events/list
from datetime import datetime, timedelta
from dateutil import tz

def fetch_upcoming_events(service, days_ahead=7, max_results=250):
    """Fetch events for display — timeMin=now, timeMax=7 days from now."""
    now = datetime.now(tz.UTC).isoformat()
    future = (datetime.now(tz.UTC) + timedelta(days=days_ahead)).isoformat()
    
    response = service.events().list(
        calendarId='primary',
        timeMin=now,
        timeMax=future,
        singleEvents=True,      # Expand recurring events into instances
        orderBy='startTime',    # Requires singleEvents=True
        maxResults=max_results
    ).execute()
    
    return response.get('items', [])
```

### Pattern 3: OAuth Scope Detection and Upgrade
**What:** Check if existing credentials have `calendar.readonly` scope using `credentials.scopes` property. If missing, show banner prompting re-auth.
**When to use:** App startup in `auth/oauth.py` before building Calendar service.
**Example:**
```python
# Source: https://googleapis.dev/python/google-auth/latest/reference/google.oauth2.credentials.html
from google.oauth2.credentials import Credentials

REQUIRED_SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/documents.readonly',
    'https://www.googleapis.com/auth/calendar.readonly',
]

def check_missing_scopes(credentials: Credentials, required_scopes: list) -> list:
    """Return list of scopes not present in credentials."""
    granted = set(credentials.scopes or [])
    return [scope for scope in required_scopes if scope not in granted]

# In get_credentials() after loading token:
if token_path.exists():
    creds = Credentials.from_authorized_user_file(str(token_path), REQUIRED_SCOPES)
    missing = check_missing_scopes(creds, REQUIRED_SCOPES)
    if missing:
        # Store in session state to show banner in UI
        st.session_state['missing_scopes'] = missing
        st.session_state['calendar_available'] = False
        # App continues without calendar features
    else:
        st.session_state['calendar_available'] = True
```

### Pattern 4: RAG Embedding Format for Calendar Events
**What:** Format calendar event as structured text with metadata for ChromaDB embedding.
**When to use:** During incremental sync — convert Calendar API event to chunk for VectorStore.
**Example:**
```python
# Claude's discretion — research-informed recommendation
def format_event_for_rag(event: dict) -> dict:
    """Convert Calendar API event to embedding-ready chunk with metadata."""
    # Extract key fields
    summary = event.get('summary', 'No title')
    description = event.get('description', '')
    start = event.get('start', {}).get('dateTime', event.get('start', {}).get('date', ''))
    end = event.get('end', {}).get('dateTime', event.get('end', {}).get('date', ''))
    attendees = event.get('attendees', [])
    attendee_emails = [a.get('email', '') for a in attendees]
    
    # Build searchable text (title + description + attendees for semantic search)
    text_parts = [summary]
    if description:
        text_parts.append(description)
    if attendee_emails:
        text_parts.append(f"Attendees: {', '.join(attendee_emails)}")
    
    text = '\n'.join(text_parts)
    
    # Metadata for filtering and provenance
    metadata = {
        'source_type': 'calendar_event',
        'event_id': event.get('id'),
        'summary': summary,
        'start_time': start,
        'end_time': end,
        'attendees': ','.join(attendee_emails),  # ChromaDB metadata is string-based
        'event_url': event.get('htmlLink', ''),
    }
    
    return {'text': text, 'metadata': metadata}
```

### Pattern 5: Weekly Grid View with Custom CSS
**What:** Use `st.markdown(unsafe_allow_html=True)` with CSS Grid to create 7-column day layout with time slot rows.
**When to use:** Dedicated calendar page (pages/calendar.py) — matches existing tile style without external dependency.
**Example:**
```python
# Source: Streamlit custom CSS patterns + https://docs.streamlit.io/develop/api-reference/layout
import streamlit as st

def render_weekly_grid(events: list):
    """Render weekly calendar grid with CSS Grid — 7 columns (days) × time rows."""
    # Generate 7-day header (Mon-Sun)
    today = datetime.now().date()
    week_start = today - timedelta(days=today.weekday())  # Monday
    days = [(week_start + timedelta(days=i)) for i in range(7)]
    
    # CSS Grid layout
    grid_html = """
    <style>
    .calendar-grid {
        display: grid;
        grid-template-columns: 60px repeat(7, 1fr);
        gap: 1px;
        background-color: #e0e0e0;
        border: 1px solid #ccc;
    }
    .time-slot { background: #f9f9f9; padding: 8px; font-size: 0.8em; color: #666; }
    .day-header { background: #4285f4; color: white; padding: 12px; font-weight: bold; text-align: center; }
    .event-cell { background: white; padding: 4px; min-height: 60px; position: relative; }
    .event-block { background: #e3f2fd; border-left: 3px solid #1976d2; padding: 4px; margin: 2px 0; font-size: 0.85em; }
    </style>
    <div class="calendar-grid">
        <div class="time-slot"></div>  <!-- Top-left corner -->
    """
    
    # Day headers
    for day in days:
        grid_html += f'<div class="day-header">{day.strftime("%a %m/%d")}</div>'
    
    # Time slots 8am-6pm (example)
    for hour in range(8, 18):
        grid_html += f'<div class="time-slot">{hour}:00</div>'
        for day in days:
            # Find events for this day+hour
            day_events = [e for e in events if _event_in_slot(e, day, hour)]
            event_html = ''.join([
                f'<div class="event-block">{e.get("summary", "No title")}<br/>'
                f'<small>{_format_duration(e)}</small></div>'
                for e in day_events
            ])
            grid_html += f'<div class="event-cell">{event_html}</div>'
    
    grid_html += '</div>'
    st.markdown(grid_html, unsafe_allow_html=True)
```

### Anti-Patterns to Avoid
- **Using SQLite for event cache when user chose live API:** Adds complexity (sync logic, staleness) without benefit — 7-day lookahead is fast enough
- **Requesting calendar.readonly in SCOPES without scope detection:** Breaks existing users with 401 errors — must detect missing scope and guide re-auth
- **Storing sync_token in memory:** Lost on restart, triggers unnecessary full re-sync — persist in SQLite or file
- **Mixing syncToken with timeMin/timeMax:** API returns error — syncToken is for full incremental sync, time filters are for live queries

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Recurring event expansion | Custom RRULE parser | `singleEvents=true` in API query | Calendar API expands recurring events into instances — handles complex RRULE patterns, timezones, exceptions |
| OAuth token refresh | Custom token expiry logic | `credentials.refresh(Request())` from google-auth | google-auth handles token expiry, refresh flow, error cases automatically |
| 410 error retry logic | Manual backoff + sync token invalidation | Catch HttpError 410, clear sync token, retry with full sync | Official pattern from Google docs — 410 means "wipe and re-sync" |
| Rate limit backoff | Custom sleep/retry | tenacity library with exponential backoff | Already in project, handles 429/500 with jitter and max retries |
| Calendar event URL generation | String interpolation for htmlLink | Use `event['htmlLink']` from API response | API provides canonical URL, handles private events, sharing settings |
| Attendee email parsing | Regex on description text | Use `event['attendees']` array from API | API provides structured attendee list with email, response status, organizer flag |

**Key insight:** Google Calendar API is mature and handles edge cases (timezones, recurring events, all-day events, private events) that custom code would miss. Use API-provided fields over parsing or construction.

## Common Pitfalls

### Pitfall 1: Sync Token Invalidation (410 Gone Error)
**What goes wrong:** After full sync and storing `syncToken`, subsequent incremental sync fails with HTTP 410 "Sync token is no longer valid, a full sync is required".
**Why it happens:** Sync tokens expire after ~weeks, or when calendar ACLs change. API design forces client to wipe local state and re-sync.
**How to avoid:** Catch `HttpError` with status 410, clear stored sync token, recursively call full sync (no syncToken param).
**Warning signs:** Logs show 410 errors, RAG search returns stale events, incremental sync stops working after weeks.

**Code pattern:**
```python
try:
    response = service.events().list(**params).execute()
except HttpError as e:
    if e.resp.status == 410:
        logger.warning("sync_token_invalid", reason=e.reason)
        # Clear stored sync token in DB/file
        clear_sync_token()
        # Trigger full re-sync
        return sync_calendar_for_rag(service, sync_token=None)
    raise
```

### Pitfall 2: OAuth Scope Upgrade Breaking Existing Users
**What goes wrong:** Adding `calendar.readonly` to SCOPES list causes existing users to get 401/403 errors on startup because their token doesn't have the new scope.
**Why it happens:** OAuth tokens are granted with specific scopes at authorization time — can't upgrade without re-auth. Requesting unavailable scope in `from_authorized_user_file()` doesn't auto-upgrade.
**How to avoid:** Detect missing scopes by checking `credentials.scopes` after loading token. Show non-blocking UI banner with "Re-authenticate for Calendar" button. App continues without calendar features until user re-auths.
**Warning signs:** After upgrade, existing users see auth errors, calendar page throws 403, logs show "insufficient authentication scopes".

**Detection pattern:**
```python
# Load token with OLD scopes, then check for NEW scopes
creds = Credentials.from_authorized_user_file(str(token_path), REQUIRED_SCOPES)
missing = [s for s in REQUIRED_SCOPES if s not in (creds.scopes or [])]
if missing:
    st.warning("Calendar requires re-authentication. Click [Re-authorize] to enable calendar features.")
    # Provide button that triggers OAuth flow with new scopes
```

### Pitfall 3: Rate Limiting on Calendar API
**What goes wrong:** Rapid polling (e.g., every 10 seconds on homepage refresh) hits Calendar API per-minute quota, returns 429 "Rate Limit Exceeded".
**Why it happens:** Calendar API enforces per-minute-per-user quotas (sliding window). Default is generous but rapid UI refreshes can exceed limits.
**How to avoid:** Cache API responses in `st.session_state` with TTL (e.g., 60 seconds). Use `@st.cache_data(ttl=60)` for homepage calendar tile queries. Daemon sync uses syncToken (minimal API calls).
**Warning signs:** Homepage slow to load, logs show 429 errors, users see "Rate limit exceeded" messages.

**Caching pattern:**
```python
@st.cache_data(ttl=60)  # Cache for 60 seconds
def get_today_events(service):
    """Cached live query for homepage tile."""
    return fetch_upcoming_events(service, days_ahead=1, max_results=5)
```

### Pitfall 4: All-Day Events Breaking Time-Based Filtering
**What goes wrong:** All-day events have `start.date` instead of `start.dateTime`, causing KeyError or type errors when parsing times.
**Why it happens:** Calendar API represents all-day events differently — `start: {date: "2026-04-06"}` vs timed events `start: {dateTime: "2026-04-06T14:00:00Z"}`.
**How to avoid:** Check for both `start.get('dateTime')` and `start.get('date')` when extracting times. Treat all-day events as starting at midnight for weekly grid placement.
**Warning signs:** Calendar page crashes on weeks with all-day events, logs show KeyError on 'dateTime'.

**Safe parsing:**
```python
def get_event_start(event):
    """Extract start time, handling both timed and all-day events."""
    start_dt = event['start'].get('dateTime')
    if start_dt:
        return datetime.fromisoformat(start_dt.replace('Z', '+00:00'))
    else:
        # All-day event — treat as midnight
        date_str = event['start']['date']
        return datetime.fromisoformat(f"{date_str}T00:00:00+00:00")
```

### Pitfall 5: AI-Suggested Event Linking Matching Wrong Events
**What goes wrong:** Rosie links task to wrong calendar event because heuristic matches on partial subject/time overlap (e.g., "Design Review" task links to "UI Design" meeting instead of "Design Review").
**Why it happens:** Email subject ≠ calendar event summary, attendee matching is fuzzy, meeting times in email text are ambiguous.
**How to avoid:** Use conservative matching: require exact subject substring match + time within ±30 min window + shared attendees. Surface confidence score, let user confirm in UI before storing link.
**Warning signs:** Users report incorrect task-event links, linked events don't match task context, Rosie links tasks to unrelated meetings.

**Matching heuristic (Claude's discretion):**
```python
def suggest_event_for_task(task_title: str, task_source_email: dict, upcoming_events: list) -> tuple[str, float]:
    """Return (event_id, confidence) for best-matching event, or (None, 0.0) if no good match."""
    # Extract hints from task/email
    email_subject = task_source_email.get('subject', '')
    email_attendees = set(task_source_email.get('to', '').split(','))
    
    best_match = None
    best_score = 0.0
    
    for event in upcoming_events:
        score = 0.0
        summary = event.get('summary', '')
        event_attendees = set(a.get('email', '') for a in event.get('attendees', []))
        
        # Subject overlap (case-insensitive, partial match)
        if summary.lower() in email_subject.lower() or email_subject.lower() in summary.lower():
            score += 0.5
        
        # Shared attendees (at least 1 overlap)
        if email_attendees & event_attendees:
            score += 0.3
        
        # Time proximity (if email has meeting time in body, parse and compare)
        # (Implementation omitted for brevity — parse email body for times)
        
        if score > best_score:
            best_score = score
            best_match = event.get('id')
    
    # Require minimum confidence 0.6 to suggest
    if best_score >= 0.6:
        return best_match, best_score
    else:
        return None, 0.0
```

## Code Examples

Verified patterns from official sources:

### 1. Full + Incremental Sync Pattern
```python
# Source: https://developers.google.com/workspace/calendar/api/guides/sync
def sync_events_incremental(service, stored_sync_token=None):
    """Perform full sync (no token) or incremental sync (with token)."""
    params = {'calendarId': 'primary', 'maxResults': 2500, 'singleEvents': True}
    if stored_sync_token:
        params['syncToken'] = stored_sync_token
    
    events = []
    next_sync_token = None
    
    while True:
        try:
            result = service.events().list(**params).execute()
        except HttpError as e:
            if e.resp.status == 410:
                # Token invalid — clear and retry full sync
                logger.info("sync_token_expired_performing_full_sync")
                return sync_events_incremental(service, stored_sync_token=None)
            raise
        
        events.extend(result.get('items', []))
        
        page_token = result.get('nextPageToken')
        if page_token:
            params['pageToken'] = page_token
        else:
            # Last page — store sync token
            next_sync_token = result.get('nextSyncToken')
            break
    
    return events, next_sync_token
```

### 2. Live Query for Homepage Tile (Today's Events)
```python
# Source: https://developers.google.com/calendar/api/v3/reference/events/list
from datetime import datetime, timedelta, timezone

def get_today_remaining_events(service):
    """Fetch remaining events for today (now → end of day)."""
    now = datetime.now(timezone.utc)
    end_of_day = now.replace(hour=23, minute=59, second=59)
    
    events = service.events().list(
        calendarId='primary',
        timeMin=now.isoformat(),
        timeMax=end_of_day.isoformat(),
        singleEvents=True,
        orderBy='startTime',
        maxResults=5
    ).execute()
    
    return events.get('items', [])
```

### 3. Scope Detection and Non-Blocking Auth Prompt
```python
# Source: https://googleapis.dev/python/google-auth/latest/reference/google.auth.credentials.html
import streamlit as st
from google.oauth2.credentials import Credentials

CALENDAR_SCOPE = 'https://www.googleapis.com/auth/calendar.readonly'

def check_calendar_scope_available(creds: Credentials) -> bool:
    """Return True if credentials have calendar.readonly scope."""
    return CALENDAR_SCOPE in (creds.scopes or [])

# In homepage or startup logic:
if not st.session_state.get('calendar_available', False):
    st.info(
        "📅 Calendar features require additional permissions. "
        "[Re-authorize](?reauth=calendar) to enable calendar integration."
    )
    # Rest of app continues — calendar tile shows "Not authorized"
```

### 4. Event URL for Provenance Links
```python
# Source: https://developers.google.com/calendar/api/v3/reference/events
def get_event_url(event: dict) -> str:
    """Return clickable URL to open event in Google Calendar web UI."""
    # API provides htmlLink field — use it directly
    return event.get('htmlLink', '')

# In task detail panel:
if task['event_id']:
    event = get_event_by_id(calendar_service, task['event_id'])
    url = get_event_url(event)
    st.markdown(f"📅 Linked event: [{event['summary']}]({url})", unsafe_allow_html=True)
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Daily quota limits | Per-minute quota (sliding window) | May 2021 | API now enforces per-minute rate limits — must cache queries and use exponential backoff |
| updatedMin for incremental sync | syncToken for incremental sync | ~2016 | syncToken is more reliable, handles ACL changes, avoids "updatedMinTooLongAgo" errors |
| Manual RRULE parsing | singleEvents=true expansion | Always available | API handles recurring event expansion — no need for custom RRULE logic |
| ChromaDB 0.3.x metadata (dict only) | ChromaDB 1.5.0+ metadata with array support | Feb 2026 | Can now use `$contains` operator for multi-valued metadata (attendees as array) — older versions required comma-separated strings |

**Deprecated/outdated:**
- `updatedMin` for long-term incremental sync — use `syncToken` instead (updatedMin can return 410 "updatedMinTooLongAgo")
- Requesting scopes in `from_authorized_user_file()` without checking `credentials.scopes` — breaks existing users on scope upgrade

## Open Questions

1. **Should streamlit-calendar component be used instead of custom CSS grid?**
   - What we know: Component provides FullCalendar.js with callbacks, custom CSS, week/month/day views
   - What's unclear: Whether component's styling matches existing tile aesthetic, integration complexity with Streamlit session state
   - Recommendation: Start with custom CSS grid (LOW-MEDIUM confidence on complexity) — matches existing style, full control. Evaluate streamlit-calendar if custom grid proves too complex.

2. **How to persist sync_token across restarts?**
   - What we know: sync_token must be stored to avoid full re-sync on every daemon restart
   - What's unclear: Best storage location — new SQLite table (`calendar_sync_state`), dotenv file, or JSON file
   - Recommendation: Store in SQLite (`CREATE TABLE IF NOT EXISTS calendar_sync (key TEXT PRIMARY KEY, value TEXT)`) — consistent with project's local-first data strategy, survives restarts, supports future multi-calendar scenarios.

3. **Rate limit budget for polling frequency?**
   - What we know: Calendar API enforces per-minute-per-user quotas (sliding window), homepage refreshes trigger queries
   - What's unclear: Exact per-minute quota value (Google docs don't publish specific number for Calendar API v3)
   - Recommendation: Cache homepage queries for 60 seconds (`@st.cache_data(ttl=60)`), daemon sync uses incremental (minimal calls). Monitor 429 errors in logs and increase cache TTL if hit.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2 |
| Config file | pyproject.toml (testpaths = ["tests"], addopts = ["--import-mode=importlib"]) |
| Quick run command | `pytest tests/test_calendar_*.py -x` |
| Full suite command | `pytest tests/ -v` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| CALC-01 | Sync events with syncToken incremental pattern | unit | `pytest tests/test_calendar_sync.py::test_incremental_sync -x` | ❌ Wave 0 |
| CALC-01 | Handle 410 error with full re-sync | unit | `pytest tests/test_calendar_sync.py::test_410_full_resync -x` | ❌ Wave 0 |
| CALC-02 | Fetch today's remaining events for homepage | unit | `pytest tests/test_calendar_client.py::test_today_events -x` | ❌ Wave 0 |
| CALC-02 | Homepage displays events in calendar tile | integration | `pytest tests/test_home_calendar_tile.py::test_calendar_tile_display -x` | ❌ Wave 0 |
| CALC-03 | Link task to event via event_id | unit | `pytest tests/test_storage.py::test_event_id_migration -x` | ✅ tests/test_storage.py (extend) |
| CALC-03 | AI-suggested event matching heuristic | unit | `pytest tests/test_calendar_linking.py::test_event_suggestion -x` | ❌ Wave 0 |
| CALC-04 | Format events for RAG embedding | unit | `pytest tests/test_calendar_formatter.py::test_format_event_for_rag -x` | ❌ Wave 0 |
| CALC-04 | Query calendar via RAG search | integration | `pytest tests/test_query_calendar_tool.py::test_query_calendar -x` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/test_calendar_*.py -x` — fast smoke test for calendar-specific modules
- **Per wave merge:** `pytest tests/ -v --cov=src/local_agent/calendar` — full suite with coverage for calendar package
- **Phase gate:** Full suite green + manual verification (homepage tile shows events, calendar page renders weekly grid, task linking works via chat tool) before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_calendar_sync.py` — covers CALC-01 (incremental sync, 410 error handling)
- [ ] `tests/test_calendar_client.py` — covers CALC-02 (live API queries for homepage tile)
- [ ] `tests/test_home_calendar_tile.py` — covers CALC-02 (homepage UI integration)
- [ ] `tests/test_calendar_linking.py` — covers CALC-03 (AI-suggested event matching)
- [ ] `tests/test_calendar_formatter.py` — covers CALC-04 (RAG embedding format)
- [ ] `tests/test_query_calendar_tool.py` — covers CALC-04 (query_calendar tool execution)
- [ ] Extend `tests/test_storage.py` with event_id migration test (schema v2→v3)
- [ ] Shared fixtures in `tests/conftest.py`:
  - `mock_calendar_service` — mock Calendar API service
  - `sample_calendar_event` — realistic Calendar API event response (timed + all-day variants)

## Sources

### Primary (HIGH confidence)
- [Google Calendar API Sync Guide](https://developers.google.com/workspace/calendar/api/guides/sync) - Incremental sync with syncToken, 410 error handling (updated 2026-04-01)
- [Google Calendar API events.list Reference](https://developers.google.com/calendar/api/v3/reference/events/list) - timeMin/timeMax, singleEvents, pagination (updated 2026-03-02)
- [google-auth Credentials Module](https://googleapis.dev/python/google-auth/latest/reference/google.oauth2.credentials.html) - credentials.scopes property, has_scopes() method
- [Google Calendar API Quota Guide](https://developers.google.com/workspace/calendar/api/guides/quota) - Per-minute rate limits, quota management (updated 2026)

### Secondary (MEDIUM confidence)
- [Scalekit: AI Agent for Gmail Calendar Scheduling](https://www.scalekit.com/blog/scheduling-tool-gmail-to-calendar-event) - Heuristic matching patterns for email-to-event linking
- [Streamlit 2026 Release Notes](https://docs.streamlit.io/develop/quick-reference/release-notes/2026) - Markdown CSS color support, custom component v2 updates
- [ChromaDB 2026 Introduction](https://thelinuxcode.com/introduction-to-chromadb-2026-a-practical-docsfirst-guide-to-semantic-search/) - Metadata filtering best practices, array support in 1.5.0
- [streamlit-calendar Component](https://github.com/im-perativa/streamlit-calendar) - FullCalendar.js wrapper for Streamlit

### Tertiary (LOW confidence)
- WebSearch results on OAuth scope upgrade patterns — no official Google guidance on detecting missing scopes after token load (pattern inferred from credentials.scopes property docs)
- WebSearch results on AI meeting scheduling heuristics — general patterns, not specific to this project's data schema

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - google-api-python-client is official library, versions verified via pip index
- Architecture (incremental sync, 410 handling): HIGH - official Google docs provide explicit patterns
- Architecture (RAG embedding format): MEDIUM - Claude's discretion based on ChromaDB best practices, not Calendar API specific
- Architecture (weekly grid CSS): MEDIUM - Streamlit custom CSS is well-documented, but weekly grid implementation is custom (no official example)
- Pitfalls: HIGH - 410 error, scope upgrade, rate limiting all documented in official sources
- AI event matching heuristic: LOW - community patterns only, no official guidance

**Research date:** 2026-04-06
**Valid until:** 2026-05-06 (30 days — Google Calendar API is stable, Streamlit updates monthly but breaking changes rare)
