---
phase: 07-calendar-integration
plan: 04
subsystem: task-event-linking
tags: [event-linking, task-detail, calendar-ui]
dependencies:
  requires: [calendar-client, event-id-schema, calendar-scope-detection]
  provides: [task-event-linking-ui]
  affects: [task-detail-panel]
tech_stack:
  added: []
  patterns: [streamlit-popover, event-linking, stale-link-detection]
key_files:
  created: []
  modified:
    - src/local_agent/pages/tasks.py
---

## What Was Built

### Task-Event Linking UI
- "Linked Event" section in task detail panel (inside collapsible expander)
- Link tasks to upcoming calendar events via dropdown (7-day lookahead)
- Linked event displays: calendar icon, clickable event title, time, attendees
- Unlink with confirmation popover
- Stale event detection: shows cleanup button when linked event no longer exists
- Graceful fallback when calendar not authorized

### Detail Panel Compactness (from verification feedback)
- Source + date condensed to one caption line
- Title + priority on same row
- Notes and Linked Event in collapsible expanders
- Priority dropdowns show "H · High", "M · Medium", "L · Low" labels
- Shorter button labels ("Complete", "Delete" vs full phrases)

### Additional Polish (from verification feedback)
- Calendar page: dark mode CSS, weekdays only, past events via fetch_week_events
- Calendar page: Today button, centered date, all-day row
- All-day events: hide "1440min" duration on dashboard and calendar
- Gmail sync: retry on transient SSL/connection errors
- Settings: friendly SSL error message

## Deviations

- Significant UI polish beyond original plan scope based on user verification feedback
- Detail panel redesigned for compactness (expanders, condensed layout)
- Calendar page improvements bundled into this checkpoint

## Self-Check: PASSED
