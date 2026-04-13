"""Tasks page with enhanced detail view and notes."""
import streamlit as st
from datetime import datetime, date, timedelta
import humanize
from local_agent.storage.models import (
    get_todo_counts, list_todos as db_list_todos,
    create_todo as db_create_todo, update_todo_status, delete_todo,
    add_note, list_notes, update_todo, get_todo_by_id, get_source_url,
    clear_event_link, list_suggestions, approve_suggestion, dismiss_suggestion, get_suggestion_count
)
from local_agent.calendar.client import fetch_upcoming_events, get_event_by_id, format_event_time

_PRIORITY_LABELS = {"high": "H · High", "medium": "M · Medium", "low": "L · Low"}


@st.dialog("New Task")
def _new_task_dialog():
    """Modal dialog for creating a new task."""
    from local_agent.resources import get_services
    conn = get_services()[0]

    new_task = st.text_input("Title", placeholder="What needs to be done?", key="dialog_task_title")
    new_desc = st.text_area("Description (optional)", placeholder="Add details...", key="dialog_task_desc", height=80)
    _pri_col, _due_col = st.columns(2)
    with _pri_col:
        new_priority = st.selectbox(
            "Priority", ["high", "medium", "low"], index=1,
            format_func=lambda p: _PRIORITY_LABELS[p], key="dialog_task_priority"
        )
    with _due_col:
        new_due = st.date_input("Due date", value=None, key="dialog_task_due", min_value=date.today())
    new_notes = st.text_area("Notes (optional)", placeholder="Add a note...", key="dialog_task_notes", height=68)

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Create", type="primary", use_container_width=True) and new_task:
            due_ts = int(datetime.combine(new_due, datetime.min.time()).timestamp()) if new_due else None
            desc = new_desc.strip() if new_desc else None
            new_id = db_create_todo(conn, title=new_task, source="user", priority=new_priority, due_date=due_ts, description=desc)
            if new_notes.strip():
                add_note(conn, new_id, new_notes.strip(), author="user")
            st.rerun()
    with col2:
        if st.button("Cancel", use_container_width=True):
            st.rerun()


def _due_date_badge(todo: dict) -> str:
    """Return a due date badge string for a task, or empty if no due date."""
    due_ts = todo.get('due_date')
    if not due_ts or todo.get('status') == 'done':
        return ""
    due = date.fromtimestamp(due_ts)
    today = date.today()
    days_left = (due - today).days

    if days_left < 0:
        return f" :red[Overdue ({abs(days_left)}d)]"
    elif days_left == 0:
        return " :orange[Due today]"
    elif days_left <= 2:
        return f" :orange[Due in {days_left}d]"
    else:
        return ""


def _render_suggestions_section(conn):
    """Render pending suggestions with approve/dismiss buttons above task list."""
    try:
        pending = list_suggestions(conn, status='pending')
    except Exception:
        return  # Table may not exist yet (pre-migration)

    if not pending:
        return  # Section completely hidden when no suggestions

    st.markdown(f"<div class='section-divider'>Suggestions ({len(pending)})</div>", unsafe_allow_html=True)
    st.caption("Review these task suggestions from your emails and docs")

    for suggestion in pending:
        with st.container(border=True):
            # Row 1: Priority badge + title
            priority_colors = {"high": "red", "medium": "orange", "low": "gray"}
            color = priority_colors.get(suggestion['priority'], 'gray')
            st.markdown(f":{color}[**{suggestion['priority'][0].upper()}**] &nbsp; {suggestion['title']}")

            # Row 2: Source excerpt (13px italic for trust)
            if suggestion['excerpt']:
                st.caption(f'From {suggestion["source_ref"]}: "{suggestion["excerpt"]}"')
            else:
                st.caption(f"From {suggestion['source_ref']}")

            # Row 3: Action buttons (equal width + spacer)
            col1, col2, _ = st.columns([1, 1, 4])
            with col1:
                if st.button("Accept", key=f"accept_{suggestion['id']}", use_container_width=True, type="primary"):
                    approve_suggestion(conn, suggestion['id'])
                    st.rerun()
            with col2:
                if st.button("Dismiss", key=f"dismiss_{suggestion['id']}", use_container_width=True):
                    dismiss_suggestion(conn, suggestion['id'])
                    st.rerun()

    st.divider()


def tasks_page():
    """Render enhanced tasks page with side-panel layout, filter tabs, detail view, and notes."""
    from local_agent.resources import get_services
    conn = get_services()[0]

    # Initialize session state — default to no selection
    if "selected_task_id" not in st.session_state:
        st.session_state.selected_task_id = None

    # Side-panel layout: list left (40%), detail right (60%)
    list_col, detail_col = st.columns([0.4, 0.6], gap="medium")

    # LEFT COLUMN: Task list with filter tabs
    with list_col:
        todo_counts = get_todo_counts(conn)
        st.title("Tasks")
        in_prog = todo_counts['in_progress']
        status_parts = [f"{todo_counts['pending']} pending"]
        if in_prog:
            status_parts.append(f"{in_prog} in progress")
        status_parts.append(f"{todo_counts['done']} completed")
        st.caption(" · ".join(status_parts))
        if st.button(":material/add: New Task", key="open_new_task_dialog", type="primary"):
            _new_task_dialog()

        # Suggestions section (above task list)
        _render_suggestions_section(conn)

        # Filter tabs
        tab_in_progress, tab_pending, tab_completed = st.tabs([
            ":material/play_circle: In Progress",
            ":material/pending: Pending",
            ":material/check_circle: Completed",
        ])

        with tab_in_progress:
            in_progress_todos = db_list_todos(conn, status="in_progress")
            _render_task_list(in_progress_todos, conn, "in_progress")

        with tab_pending:
            pending_todos = db_list_todos(conn, status="pending")
            _render_task_list(pending_todos, conn, "pending")

        with tab_completed:
            completed_todos = db_list_todos(conn, status="done")
            with st.container(height=400, border=False):
                _render_completed_list(completed_todos, conn)

    # RIGHT COLUMN: Detail panel (marker for CSS border-left scoping)
    with detail_col:
        st.markdown('<span class="task-detail-marker"></span>', unsafe_allow_html=True)
        if st.session_state.selected_task_id is None:
            st.info("Select a task to view details")
        else:
            task = get_todo_by_id(conn, st.session_state.selected_task_id)
            if task is None:
                st.session_state.selected_task_id = None
                st.info("Task no longer exists. Please select another task.")
            else:
                _render_detail_panel(conn, task)


def _render_task_list(todos: list[dict], conn, filter_name: str):
    """Render task list for a given filter."""
    if not todos:
        if filter_name == "pending":
            st.info("No pending tasks yet.")
        elif filter_name == "in_progress":
            st.info("No tasks in progress.")
        elif filter_name == "completed":
            st.info("No completed tasks yet.")
        else:
            st.info("No tasks yet.")
        return

    for todo in todos:
        priority_colors = {"high": "red", "medium": "orange", "low": "gray"}
        color = priority_colors.get(todo['priority'], 'gray')
        priority_letter = todo['priority'][0].upper()
        robot_emoji = ":material/smart_toy: " if todo['source'] == 'ai' else ""

        # Colored priority badge + task title + due date warning
        due_badge = _due_date_badge(todo)
        if todo['status'] == 'done':
            label = f":{color}[**{priority_letter}**] &nbsp; {robot_emoji}~~{todo['title']}~~"
        else:
            label = f":{color}[**{priority_letter}**] &nbsp; {robot_emoji}{todo['title']}{due_badge}"

        is_selected = st.session_state.selected_task_id == todo['id']
        button_type = "primary" if is_selected else "secondary"

        if st.button(label, key=f"task_{filter_name}_{todo['id']}", use_container_width=True, type=button_type):
            st.session_state.selected_task_id = todo['id']
            st.rerun()


def _render_completed_list(todos: list[dict], conn):
    """Render completed tasks grouped by completion date, last 7 days only."""
    if not todos:
        st.info("No completed tasks yet.")
        return

    from datetime import timedelta
    cutoff = datetime.now() - timedelta(days=7)
    cutoff_ts = cutoff.timestamp()

    # Filter to last 7 days and group by date
    recent = [t for t in todos if t.get('completed_at') and t['completed_at'] >= cutoff_ts]

    if not recent:
        st.info("No tasks completed in the last 7 days.")
        return

    # Sort by completed_at descending
    recent.sort(key=lambda t: t['completed_at'], reverse=True)

    current_date = None
    for todo in recent:
        completed_dt = datetime.fromtimestamp(todo['completed_at'])
        task_date = completed_dt.strftime("%a %b %-d")

        if task_date != current_date:
            current_date = task_date
            st.markdown(
                f"<div class='section-divider'>{task_date}</div>",
                unsafe_allow_html=True
            )

        priority_colors = {"high": "red", "medium": "orange", "low": "gray"}
        color = priority_colors.get(todo['priority'], 'gray')
        priority_letter = todo['priority'][0].upper()
        robot_emoji = ":material/smart_toy: " if todo['source'] == 'ai' else ""
        label = f":{color}[**{priority_letter}**] &nbsp; {robot_emoji}~~{todo['title']}~~"

        is_selected = st.session_state.selected_task_id == todo['id']
        button_type = "primary" if is_selected else "secondary"

        if st.button(label, key=f"task_completed_{todo['id']}", use_container_width=True, type=button_type):
            st.session_state.selected_task_id = todo['id']
            st.rerun()


def _render_detail_panel(conn, task: dict):
    """Render detail panel with task info, editable form, and notes."""
    # Source + date on one line
    created_dt = datetime.fromtimestamp(task['created_at'])
    if task['source'] == 'user':
        source_label = f":material/person: Created {humanize.naturaldate(created_dt)}"
    else:
        source_url = get_source_url(task)
        if source_url:
            source_label = f"[:material/smart_toy: AI-extracted]({source_url}) · {humanize.naturaldate(created_dt)}"
        else:
            source_label = f":material/smart_toy: AI-extracted · {humanize.naturaldate(created_dt)}"
    st.caption(source_label)

    # Multi-source provenance: check if source_doc_id contains comma-separated values
    source_doc_id = task.get('source_doc_id', '')
    if source_doc_id and ',' in source_doc_id:
        secondary_ids = [sid.strip() for sid in source_doc_id.split(',')[1:]]
        secondary_refs = []
        for sid in secondary_ids:
            # Try to construct a URL for secondary source
            if sid.startswith('msg:'):
                secondary_refs.append(f"[Email](https://mail.google.com/mail/u/0/#inbox/{sid.replace('msg:', '')})")
            elif sid.startswith('doc:'):
                secondary_refs.append(f"[Document](https://docs.google.com/document/d/{sid.replace('doc:', '')}/edit)")
            else:
                secondary_refs.append(sid)
        if secondary_refs:
            st.caption(f"Also mentioned in: {', '.join(secondary_refs)}")

    # Title as header with inline edit toggle
    edit_key = f"_editing_task_{task['id']}"
    is_editing = st.session_state.get(edit_key, False)

    if is_editing:
        with st.form("edit_task_form"):
            new_title = st.text_input("Title", value=task['title'], label_visibility="collapsed")
            new_desc = st.text_area("Description", value=task.get('description') or '', placeholder="Add a description...", height=80, label_visibility="collapsed")
            _pri_col, _due_col = st.columns(2)
            with _pri_col:
                priority_options = ["high", "medium", "low"]
                current_idx = priority_options.index(task['priority'])
                new_priority = st.selectbox("Priority", priority_options, index=current_idx, label_visibility="collapsed", format_func=lambda p: _PRIORITY_LABELS[p])
            with _due_col:
                current_due = date.fromtimestamp(task['due_date']) if task.get('due_date') else None
                new_due = st.date_input("Due date", value=current_due, key="edit_due_date")
            col_save, col_cancel = st.columns(2)
            with col_save:
                if st.form_submit_button(":material/check: Save", use_container_width=True, type="primary") and new_title:
                    due_ts = int(datetime.combine(new_due, datetime.min.time()).timestamp()) if new_due else None
                    desc = new_desc.strip() if new_desc.strip() else None
                    update_todo(conn, task['id'], title=new_title, priority=new_priority, due_date=due_ts, description=desc)
                    st.session_state[edit_key] = False
                    st.rerun()
            with col_cancel:
                if st.form_submit_button(":material/close: Cancel", use_container_width=True):
                    st.session_state[edit_key] = False
                    st.rerun()
    else:
        _title_col, _edit_col = st.columns([20, 1], vertical_alignment="center")
        with _title_col:
            priority_colors = {"high": "red", "medium": "orange", "low": "gray"}
            p_color = priority_colors.get(task['priority'], 'gray')
            due_badge = _due_date_badge(task)
            due_text = ""
            if task.get('due_date'):
                due_date_str = date.fromtimestamp(task['due_date']).strftime("%b %-d")
                due_text = f" · Due {due_date_str}"
            st.markdown(f"### :{p_color}[{task['priority'][0].upper()}] {task['title']}")
            if due_badge or due_text:
                st.caption(f":material/event:{due_text}{due_badge}")
        with _edit_col:
            if st.button(":material/edit:", key="edit_title_btn", type="tertiary"):
                st.session_state[edit_key] = True
                st.rerun()

        # Description below title
        if task.get('description'):
            st.markdown(task['description'])

    # Action buttons — transitions depend on current status
    status = task['status']
    if status == 'pending':
        col1, col2 = st.columns(2)
        with col1:
            if st.button(":material/play_circle: Start", key="start_btn", use_container_width=True, type="primary"):
                update_todo_status(conn, task['id'], "in_progress")
                st.rerun()
        with col2:
            if st.button(":material/check_circle: Complete", key="complete_btn", use_container_width=True, type="secondary"):
                update_todo_status(conn, task['id'], "done")
                st.rerun()
    elif status == 'in_progress':
        col1, col2 = st.columns(2)
        with col1:
            if st.button(":material/check_circle: Complete", key="complete_btn", use_container_width=True, type="primary"):
                update_todo_status(conn, task['id'], "done")
                st.rerun()
        with col2:
            if st.button(":material/undo: Pending", key="back_pending_btn", use_container_width=True, type="secondary"):
                update_todo_status(conn, task['id'], "pending")
                st.rerun()
    else:  # done
        col1, col2 = st.columns(2)
        with col1:
            if st.button(":material/undo: Reopen", key="reopen_btn", use_container_width=True, type="secondary"):
                update_todo_status(conn, task['id'], "pending")
                st.rerun()
        with col2:
            if st.button(":material/play_circle: Resume", key="resume_btn", use_container_width=True, type="secondary"):
                update_todo_status(conn, task['id'], "in_progress")
                st.rerun()

    # Notes
    notes = list_notes(conn, task['id'])
    with st.expander(f"Notes ({len(notes)})", expanded=bool(notes)):
        if notes:
            for note in notes:
                timestamp = datetime.fromtimestamp(note['created_at'])
                author_label = "You" if note['author'] == 'user' else "Rosie"
                st.caption(f"{author_label} · {humanize.naturaltime(timestamp)}")
                st.write(note['content'])
        with st.form("add_note_form", clear_on_submit=True):
            note_content = st.text_area("Add a note", label_visibility="collapsed", placeholder="Type your note...", height=68)
            submitted = st.form_submit_button("Add Note", type="primary")
            if submitted and note_content:
                add_note(conn, task['id'], note_content, author="user")
                st.rerun()

    # Linked Event
    with st.expander("Linked Event", expanded=bool(task.get('event_id'))):
        calendar_service = st.session_state.get('_calendar_service')
        calendar_available = st.session_state.get('calendar_available', False)

        if not calendar_available:
            st.caption("Calendar not connected. Go to Settings to authorize.")
        elif task.get('event_id'):
            linked_event = None
            try:
                linked_event = get_event_by_id(calendar_service, task['event_id'])
            except Exception:
                pass

            if linked_event:
                event_summary = linked_event.get('summary', 'Unknown event')
                event_time = format_event_time(linked_event)
                event_url = linked_event.get('htmlLink', '')

                if event_url:
                    st.markdown(
                        f":material/calendar_month: "
                        f"<a href='{event_url}' target='_blank' rel='noopener noreferrer'>"
                        f"{event_summary}</a> · {event_time}",
                        unsafe_allow_html=True
                    )
                else:
                    st.write(f":material/calendar_month: {event_summary} · {event_time}")

                attendees = linked_event.get('attendees', [])
                if attendees:
                    attendee_emails = [a.get('email', '') for a in attendees[:5]]
                    st.caption(f"Attendees: {', '.join(attendee_emails)}")

                with st.popover("Unlink event", use_container_width=True):
                    st.warning("Remove event link?")
                    if st.button("Yes, unlink", key="confirm_unlink_btn", type="primary", use_container_width=True):
                        clear_event_link(conn, task['id'])
                        st.rerun()
            else:
                st.caption(f"Linked event (ID: {task['event_id']}) no longer exists.")
                if st.button("Remove stale link", key="remove_stale_link"):
                    clear_event_link(conn, task['id'])
                    st.rerun()
        else:
            if st.button(":material/link: Link to event", key="show_link_dropdown"):
                st.session_state['_show_event_link'] = True

            if st.session_state.get('_show_event_link', False):
                try:
                    upcoming = fetch_upcoming_events(calendar_service, days_ahead=7, max_results=20)
                    if upcoming:
                        event_options = {}
                        for ev in upcoming:
                            time_str = format_event_time(ev)
                            summary = ev.get('summary', 'No title')
                            label = f"{time_str} - {summary}"
                            event_options[label] = ev.get('id')

                        selected_label = st.selectbox(
                            "Select an event",
                            options=list(event_options.keys()),
                            key="event_link_select",
                            label_visibility="collapsed",
                            placeholder="Choose an upcoming event..."
                        )

                        if selected_label and st.button("Link", key="confirm_link_btn", type="primary"):
                            selected_event_id = event_options[selected_label]
                            update_todo(conn, task['id'], event_id=selected_event_id)
                            st.session_state['_show_event_link'] = False
                            st.rerun()
                    else:
                        st.caption("No upcoming events in the next 7 days.")
                except Exception as e:
                    st.warning(f"Could not load events: {e}")

    # Delete — at bottom, out of the way
    st.markdown("")
    with st.popover(":material/delete: Delete task", use_container_width=False):
        st.warning(f"Delete **{task['title']}**? This cannot be undone.")
        if st.button("Yes, delete", key="confirm_delete_btn", type="primary", use_container_width=True):
            delete_todo(conn, task['id'])
            st.session_state.selected_task_id = None
            st.rerun()
