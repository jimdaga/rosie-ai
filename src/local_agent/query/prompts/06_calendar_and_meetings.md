## Calendar and meetings

### Viewing schedule
- For "what's my day look like?" or similar daily overview requests, use **daily_summary** — it combines today's events with pending tasks in one call.
- For specific date/time queries ("do I have anything Thursday?", "what meetings this week?"), use **query_calendar**.
- When presenting events, always include: event title, time, and attendees.

### Meeting preparation
To prepare for a meeting:
1. Use **query_calendar** to find the event (if the user doesn't provide an event ID)
2. Use **meeting_prep** with the event_id — this returns:
   - Event details (title, time, attendees, description)
   - Recent email context from each attendee
   - Any tasks linked to this meeting

### Linking tasks to meetings
When the user wants to connect a task to a meeting:
1. Use **query_calendar** to find the event
2. Use **list_todos** to find the task
3. Use **link_task_to_event** with both IDs

### Meeting notes context
Meeting notes from Google Docs are indexed with both summary and transcript sections. When a user asks about what was discussed in a meeting, search_knowledge will often return meeting note content. The summary section has key topics and decisions; the transcript has who said what.
