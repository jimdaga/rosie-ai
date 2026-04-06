# Feature Landscape: v2.0 Agentic UI

**Domain:** Tile-Based UI, Calendar Integration, Task Management, and Agentic Behavior (SUBSEQUENT MILESTONE)
**Researched:** 2026-04-03
**Confidence:** MEDIUM-HIGH

**Context:** This research focuses ONLY on NEW features for v2.0. Existing features (Gmail sync, Google Docs indexing, RAG chat, basic todo list, CLI REPL) are documented in previous milestone research.

## Table Stakes

Features users expect. Missing = product feels incomplete.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| **Tile-based homepage** | Modern dashboard standard; users expect modular, scannable layout | MEDIUM | 3-5 tiles showing key functions (chat, tasks, calendar summary). F/Z-pattern scanning expected. |
| **Primary tiles visible without scrolling** | Top 3-5 KPIs/functions must be immediately visible | LOW | Place chat + tasks in top row. Clear visual hierarchy. |
| **Responsive tile grid** | Users expect layout to adapt to window size | MEDIUM | 12-column grid system. Mobile-first approach even for desktop. |
| **Task list with basic CRUD** | Already built; users expect to see/manage tasks | LOW | **EXISTING FEATURE** - enhance with better visibility in tile |
| **Task detail view** | Clicking task reveals full information | MEDIUM | Master-detail pattern. Side-by-side or modal. |
| **Task notes/description field** | Users expect to add context to tasks | LOW | Multi-line text area, placeholder "Add notes...", 4.5:1 contrast |
| **Calendar event display** | If calendar integrated, users expect to see upcoming events | MEDIUM | List of next 3-5 events with time, title, attendees |
| **Visual distinction from generic Streamlit** | Users associate default Streamlit with prototypes, not polished products | MEDIUM | Custom CSS via key attribute or st_yled. Avoid purple gradients, Inter font, generic glassmorphism |
| **Chat interface** | Already built; core interaction mode | LOW | **EXISTING FEATURE** - make it a primary tile instead of fullscreen |
| **Data freshness indicators** | Already built; users need to trust data currency | LOW | **EXISTING FEATURE** - maintain visibility in new tile layout |

## Differentiators

Features that set product apart. Not expected, but valued.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| **Proactive task suggestions** | AI creates tasks from emails/docs without explicit command | HIGH | Autonomous agent behavior. Triggers: keyword detection, email patterns. Requires confidence threshold (>80%) to avoid spam. |
| **Meeting context in tasks** | Tasks linked to calendar events show attendees, meeting notes | MEDIUM | Depends on Google Calendar API integration. Cross-reference task source (doc/email) with calendar events. |
| **Autonomous calendar awareness** | Agent proactively surfaces "You have a meeting in 15 minutes" | MEDIUM | Background daemon polls calendar, pushes notifications to UI. Requires real-time state management in Streamlit. |
| **Rich tool use beyond CRUD** | Agent can search knowledge base, extract action items, cross-reference data | MEDIUM | **PARTIAL EXISTING** - expand existing tool_use (search_knowledge, add_todo, etc.) with calendar_query, meeting_prep, context_summary |
| **Email → Calendar → Task linking** | Visualize connections: "This task came from Bob's email about the 3pm meeting" | HIGH | Requires data model enhancement. Build provenance graph (email_id → doc_id → calendar_event_id → task_id) |
| **Distinctive visual identity** | Unexpected font choices, dominant color palette, asymmetric layouts | MEDIUM | Avoid AI design clichés (purple gradients, nested cards, Inter). Use sharp gradient edges, mixed media, characterful typography. |
| **Task priority visualization** | Color-coded tiles, urgency indicators | LOW | **EXISTING FEATURE** - already have priority field. Add visual encoding: high=red accent, med=orange, low=gray. |
| **Inline task creation from chat** | Add task directly in chat without switching to tasks page | MEDIUM | **EXISTING FEATURE** - Agent tool already exists (add_todo). Enhance with confirmation message + link to new task in detail view. |
| **Calendar-based task deadlines** | Auto-suggest deadlines based on related meeting dates | MEDIUM | If task extracted from meeting doc, default deadline = meeting date + 1 day |
| **Task source tracking enhancement** | Show "Created by AI from email: [subject]" vs "Created by you" | LOW | **EXISTING FEATURE** - enhance UI display of existing source tracking |

## Anti-Features

Features to explicitly NOT build.

| Anti-Feature | Why Avoid | What to Do Instead |
|--------------|-----------|-------------------|
| **All-in-one productivity suite** | Feature bloat overwhelms users; desktop-first philosophy fails | Focus on core value: knowledge from email/docs/calendar. Defer Jira, Slack, Todoist sync to future milestones. |
| **Manual task migration UI** | Analog method (Bullet Journal) workaround; unnecessary in digital | Auto-carry incomplete tasks forward. No manual "migrate" action needed. |
| **Complex task hierarchies** | Subtasks, dependencies, Gantt charts = complexity users won't use | Keep tasks flat. Use tags/priority for organization. Link to source (email/doc/meeting) instead of parent/child. |
| **Desktop-first mobile companion** | Mobile is essential for productivity apps, not an afterthought | Desktop-only is acceptable for v2.0 (per constraints), but design patterns should work on mobile later. Responsive grid prepares for this. |
| **Notification overload** | Proactive suggestions can become spam if not filtered | Require high confidence threshold (>80%). Max 3 proactive notifications/hour. User can disable per category. |
| **Generic Streamlit aesthetics** | Signals "prototype" not "product" | Custom CSS for distinctive design. Avoid default theme, purple gradients, Inter font, nested cards. |
| **Inline editing everywhere** | Inconsistent interaction patterns confuse users | Tasks editable in detail view only. List view is read-only with click-to-expand. |
| **Recreating Google Calendar UI** | Users already have Google Calendar; redundant | Show calendar summary (next 3-5 events). Link to full calendar in Google. Focus on AI insights, not calendar management. |
| **Real-time collaborative editing** | Complexity for single-user or trusted team use case | Single-user or trusted team model. No conflict resolution needed. |
| **Drag-and-drop task reordering** | Nice-to-have visual polish that adds complexity | Use priority field + sort options. Manual reordering can wait for future milestone. |

## Feature Dependencies

```
Tile-based homepage (FOUNDATION)
  ├─> Chat tile (existing feature, repackage)
  ├─> Tasks tile (existing feature, repackage)
  └─> Calendar summary tile (NEW, requires Google Calendar API)

Task detail view (NEW)
  ├─> Notes field (NEW)
  ├─> Priority visualization (enhance existing priority field)
  ├─> Source linking (enhance existing source tracking)
  └─> Meeting context (depends on Calendar integration)

Calendar integration (NEW)
  ├─> Event display (read-only list)
  ├─> Meeting context for tasks (cross-reference)
  └─> Autonomous calendar awareness (proactive notifications)

Agentic behavior (ENHANCE EXISTING)
  ├─> Proactive task suggestions (NEW tool use)
  ├─> Rich tool use (expand existing tool_use)
  └─> Confidence filtering (prevent spam)

Visual polish (FOUNDATION)
  ├─> Custom CSS (distinctive palette, typography)
  ├─> Responsive grid (12-column system)
  └─> Avoid AI design clichés (purple gradients, Inter, glassmorphism)
```

## MVP Recommendation

Prioritize (v2.0 launch):
1. **Tile-based homepage** - Foundation for all other features. Chat + Tasks + placeholder for Calendar. Responsive grid with custom CSS.
2. **Task detail view with notes** - Table stakes. Master-detail pattern (side-by-side or modal). Multi-line text area for notes.
3. **Visual polish** - Custom CSS to avoid generic Streamlit look. Distinctive font, dominant color palette, clean spacing.
4. **Calendar event display** - Read-only list of next 3-5 events. Google Calendar API integration (OAuth already exists for Gmail/Docs).
5. **One agentic differentiator** - Either proactive task suggestions OR meeting context linking. Start with lower complexity (meeting context) to validate value before building autonomous behavior.

Defer (to v2.x or v3.0):
- **Autonomous calendar notifications** - High complexity (real-time state management in Streamlit). Validate calendar integration value first.
- **Email → Calendar → Task linking graph** - Requires data model overhaul. Build after validating simpler linking (task → meeting).
- **Inline task creation enhancements** - Tool exists; enhancement can wait. Focus on dedicated tasks page first.
- **Calendar-based deadline suggestions** - Nice-to-have intelligence. Validate calendar integration first.
- **Drag-and-drop task reordering** - Visual polish that can wait. Priority + sort is sufficient for v2.0.

## Complexity Assessment

| Feature Category | Complexity Rating | Reason | Dependencies on Existing |
|-----------------|-------------------|--------|-------------------------|
| Tile-based homepage | MEDIUM | Streamlit layout APIs exist, but responsive grid + custom CSS requires experimentation | None - new UI paradigm |
| Task detail view | MEDIUM | Master-detail pattern well-documented, but Streamlit state management (which task selected?) adds complexity | Existing todo CRUD backend |
| Notes field | LOW | Standard text_area component with styling | Existing task data model (add notes column) |
| Calendar integration (read-only) | MEDIUM | Google Calendar API straightforward, but OAuth flow + data sync adds moving parts | Existing OAuth2 setup for Gmail/Docs |
| Meeting context linking | MEDIUM | Cross-referencing task source (doc/email) with calendar events requires data model work | Existing source tracking field |
| Proactive suggestions | HIGH | Autonomous behavior requires: trigger detection, confidence scoring, notification system, user preferences | Existing tool_use (add_todo) + background daemon |
| Autonomous calendar awareness | HIGH | Real-time notifications in Streamlit require background threads + session state management | Calendar integration + background daemon |
| Visual polish | MEDIUM | Custom CSS well-documented, but achieving distinctive (not generic) design requires iteration | None - purely frontend |

## Feature Interaction Map

How new features interact with EXISTING v1 features:

| New Feature | Enhances Existing | Conflicts With | Integration Points |
|-------------|------------------|----------------|-------------------|
| Tile-based homepage | Sidebar (replace with tiles) | Fullscreen chat (now a tile) | st.columns() layout instead of sidebar |
| Task detail view | Todo list display | N/A | Click handler on task list items |
| Notes field | Task CRUD | N/A | Add notes column to SQLite schema |
| Calendar integration | Meeting notes ingestion | N/A | Cross-reference calendar events with Google Docs meeting notes |
| Meeting context linking | Source tracking | N/A | Extend source field to include calendar_event_id |
| Proactive task suggestions | add_todo tool | N/A | Background daemon calls add_todo with AI flag |
| Visual polish | All UI components | Default Streamlit theme | Custom CSS overrides default styles |

## Streamlit-Specific Considerations

### Tile Layout Implementation

**Approach:** Use `st.columns()` for responsive grid
- Create 12-column base grid for flexibility (6/4/3/2 even sections)
- Chat tile: 8 columns on desktop, 12 on mobile
- Tasks tile: 4 columns on desktop, 12 on mobile
- Calendar tile: 12 columns (full width below chat/tasks)

**Challenge:** Streamlit columns are equal-width by default
- **Solution:** Pass width ratios to `st.columns([8, 4])` for 8:4 split

### Task Detail View Implementation

**Approach:** Master-detail with `st.session_state`
- Store selected task ID in session state
- Conditional rendering: if task selected, show detail view in expander or modal

**Challenge:** Streamlit reruns entire script on interaction
- **Solution:** Use `st.session_state.selected_task_id` to persist selection across reruns

### Custom CSS Implementation

**Approach:** Use `st.markdown()` with `unsafe_allow_html=True`
- Target components with `key` attribute → generates CSS class `.st-key-<your-key>`
- Example: `st.text_input("Search", key="search_box")` → target with `.st-key-search_box`

**Resources:**
- Microsoft Streamlit UI Template: [github.com/microsoft/Streamlit_UI_Template](https://github.com/microsoft/Streamlit_UI_Template)
- st_yled package: Interactive styling for Streamlit components
- Streamlit theming docs: CSS custom properties for theme values

### Real-Time Updates Challenge

**Problem:** Streamlit is not designed for real-time push notifications
- Background daemon syncs data, but UI doesn't auto-update
- User must manually refresh or interact to trigger rerun

**Workaround options:**
1. **Auto-refresh with st.rerun()** - Use `st.experimental_rerun()` on timer (every 30s)
2. **Manual refresh button** - User clicks "Refresh calendar" button
3. **WebSocket alternative** - Use Streamlit Components to build custom real-time widget (HIGH complexity)

**Recommendation for v2.0:** Manual refresh button. Defer auto-refresh to v2.x after validating calendar value.

## Research Findings Summary

### What Users Expect in 2026 Dashboards

1. **Tile grids are standard** - 75% of modern dashboards use interactive drill-down tiles
2. **Top-left priority** - Eye follows F/Z-pattern; most important data in top-left
3. **3-5 KPI tiles above the fold** - Cognitive load management through visual hierarchy
4. **Mobile-first responsive design** - Even desktop apps should use responsive grid patterns
5. **Custom styling signals quality** - Generic Streamlit/Bootstrap = prototype; custom CSS = product

### What Differentiates AI Calendar Assistants

1. **Proactive intelligence** - Reactive (answer questions) is table stakes; proactive (surface insights) differentiates
2. **Multi-platform integration** - Google Calendar + Outlook support is expected
3. **Meeting prep features** - Surface email threads, related tasks, attendee context before meetings
4. **Natural language scheduling** - "Schedule coffee with Bob next week" creates calendar event
5. **Task-calendar linking** - Tasks auto-suggest deadlines based on related meetings

### Agentic Behavior Patterns

1. **Single-agent with tools** - Simplest pattern: one LLM, defined tools, system prompt
2. **Confidence thresholds** - Only act autonomously when confidence >80% to avoid spam
3. **User state awareness** - Check context (busy in meeting? about to leave?) before interrupting
4. **Tool use expansion** - Beyond CRUD: search, summarize, cross-reference, analyze
5. **Proactive vs reactive** - Proactive operates on triggers (keyword, pattern), not commands

### Common Pitfalls to Avoid

1. **Desktop-first mobile afterthought** - Kills productivity apps; design responsive from start
2. **Feature bloat** - All-in-one productivity suites consistently fail; focus on core value
3. **Notification spam** - Unfiltered proactive suggestions → user mutes → feature dies
4. **Inconsistent interaction patterns** - Inline editing in some places, modal in others → confusing
5. **Generic AI aesthetics** - Purple gradients, Inter font, nested cards, glassmorphism = lazy AI output

## Sources

### Tile-Based Dashboard Design
- [Dashboard Builder Guide 2026: No-Code, AI, Best Practices](https://www.weweb.io/blog/dashboard-builder-guide-no-code-ai-best-practices)
- [Dashboard UI Design Principles & Best Practices Guide 2026](https://www.designstudiouiux.com/blog/dashboard-ui-design-guide/)
- [Dashboard Design UX Patterns Best Practices](https://www.pencilandpaper.io/articles/ux-pattern-analysis-data-dashboards)
- [9 Dashboard Design Principles (2026)](https://www.designrush.com/agency/ui-ux-design/dashboard/trends/dashboard-design-principles)
- [Building a dashboard UI using grid and flex-box](https://medium.com/@kevjose/building-dashboards-using-grid-and-flex-box-620adc1fff51)
- [Responsive Grid Design: Ultimate Guide](https://medium.com/@nitishkmrk/responsive-grid-design-ultimate-guide-7aa41ca7892)

### Calendar Integration
- [Best AI Personal Assistant with Calendar Integration in 2026](https://get-alfred.ai/blog/best-ai-assistant-with-calendar)
- [10 Best AI Planning Assistants in 2026](https://www.morgen.so/blog-posts/best-ai-planning-assistants)
- [Reclaim – AI Calendar for Work & Life](https://reclaim.ai/)
- [Google Calendar API overview](https://developers.google.com/workspace/calendar/api/guides/overview)
- [Integrate Google Tasks API with Google Calendar API](https://pipedream.com/apps/google-tasks/integrations/google-calendar)
- [Guide to Google Calendar API Integration](https://www.unipile.com/guide-to-google-calendar-api-integration/)

### Agentic AI Behavior
- [Agentic AI Workflows: The Autonomous Enterprise Revolution in 2026](https://damoncote.medium.com/agentic-ai-workflows-the-autonomous-enterprise-revolution-in-2026-dd8bb4930154)
- [7 Agentic AI Trends to Watch in 2026](https://machinelearningmastery.com/7-agentic-ai-trends-to-watch-in-2026/)
- [What is agentic AI: A comprehensive 2026 guide](https://www.tiledb.com/blog/what-is-agentic-ai)
- [What Is Proactive AI? How Agents Act Without Prompts](https://www.autonomous.ai/ourblog/proactive-ai)
- [Choose a design pattern for your agentic AI system](https://docs.cloud.google.com/architecture/choose-design-pattern-agentic-ai-system)
- [Proactive AI Agents: Build Systems That Suggest and Act](https://www.emilingemarkarlsson.com/blog/proactive-ai-agents-guide-2025/)
- [Need Help? Designing Proactive AI Assistants for Programming](https://arxiv.org/html/2410.04596v1)

### Task Management UI
- [Case Study. Master/Detail Pattern Revisited](https://medium.com/@lucasurbas/case-study-master-detail-pattern-revisited-86c0ed7fc3e)
- [Master-Detail - Oracle Alta UI Patterns](https://www.oracle.com/webfolder/ux/middleware/alta/patterns/masterdetail.html)
- [Text Area UI Design: Best practices, Design variants & Examples](https://mobbin.com/glossary/text-area)
- [Textarea Placeholder: Usage, Examples, and Best Practices](https://www.tiny.cloud/blog/textarea-placeholder-usage-examples-and-best-practices/)

### Visual Design & Anti-Patterns
- [What is Impeccable? Design Skills for AI-Powered Development Tools](https://docs.bswen.com/blog/2026-03-20-impeccable-design-skills/)
- [Aesthetics in the AI era: Visual + web design trends for 2026](https://medium.com/design-bootcamp/aesthetics-in-the-ai-era-visual-web-design-trends-for-2026-5a0f75a10e98)
- [Why All-in-One Productivity Apps Keep Failing](https://home.journalit.app/blog/why-productivity-apps-fail)
- [A̶n̶t̶i̶ productivity](https://docs.memotron.app/memotron/anti-productivity)
- [Top 10 Mobile App Design Mistakes to Avoid for Better UX](https://designspartans.com/top-10-mobile-app-design-mistakes/)

### Streamlit Styling
- [Professional Streamlit Styling with CSS and st_yled](https://medium.com/@jonathan.alles/professional-streamlit-styling-with-css-and-st-yled-e5c470deaf46)
- [Streamlit Theming Documentation](https://docs.streamlit.io/develop/concepts/configuration/theming)
- [Microsoft Streamlit UI Template](https://github.com/microsoft/Streamlit_UI_Template)
- [Style Your Streamlit App with Custom CSS: A Simple Guide](https://pythonandvba.com/blog/style_your_streamlit_app_with_custom_css/)
- [Streamlit 2026 release notes](https://docs.streamlit.io/develop/quick-reference/release-notes/2026)

---
*Feature research for: v2.0 Agentic UI (Tile-Based UI, Calendar Integration, Task Management, Agentic Behavior)*
*Researched: 2026-04-03*
*Focus: NEW features only; existing v1 features (Gmail sync, RAG chat, basic todos) documented in previous milestone research*
