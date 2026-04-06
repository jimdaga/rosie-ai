"""Tasks page with enhanced detail view and notes."""
import streamlit as st
from datetime import datetime
import humanize
from local_agent.storage.models import (
    get_todo_counts, list_todos as db_list_todos,
    create_todo as db_create_todo, update_todo_status, delete_todo,
    add_note, list_notes, update_todo, get_todo_by_id, get_source_url
)


def tasks_page():
    """Render enhanced tasks page with side-panel layout, filter tabs, detail view, and notes."""
    from local_agent.resources import get_services
    conn = get_services()[0]

    # Initialize session state
    if "selected_task_id" not in st.session_state:
        st.session_state.selected_task_id = None

    # Side-panel layout: list left (40%), detail right (60%)
    list_col, detail_col = st.columns([0.4, 0.6], gap="medium")

    # LEFT COLUMN: Task list with filter tabs
    with list_col:
        st.title("Tasks")

        # Quick add form at top
        with st.form("add_task_form", clear_on_submit=True):
            new_task = st.text_input("New task", label_visibility="collapsed", placeholder="Add a task...")
            if st.form_submit_button("Add Task", use_container_width=True) and new_task:
                db_create_todo(conn, title=new_task, source="user")
                st.rerun()

        st.divider()

        # Filter tabs
        tab_pending, tab_completed, tab_all = st.tabs(["Pending", "Completed", "All"])

        with tab_pending:
            pending_todos = db_list_todos(conn, status="pending")
            _render_task_list(pending_todos, conn, "pending")

        with tab_completed:
            completed_todos = db_list_todos(conn, status="done")
            _render_task_list(completed_todos, conn, "completed")

        with tab_all:
            all_todos = db_list_todos(conn)
            _render_task_list(all_todos, conn, "all")

    # RIGHT COLUMN: Detail panel
    with detail_col:
        if st.session_state.selected_task_id is None:
            st.info("Select a task to view details")
        else:
            task = get_todo_by_id(conn, st.session_state.selected_task_id)
            if task is None:
                # Task was deleted
                st.session_state.selected_task_id = None
                st.info("Task no longer exists. Please select another task.")
            else:
                _render_detail_panel(conn, task)


def _render_task_list(todos: list[dict], conn, filter_name: str):
    """Render task list for a given filter."""
    if not todos:
        if filter_name == "pending":
            st.info("No pending tasks yet.")
        elif filter_name == "completed":
            st.info("No completed tasks yet.")
        else:
            st.info("No tasks yet. Add one above!")
        return

    for todo in todos:
        priority_colors = {"high": "red", "medium": "orange", "low": "gray"}
        color = priority_colors.get(todo['priority'], 'gray')
        priority_letter = todo['priority'][0].upper()
        robot_emoji = " :robot_face:" if todo['source'] == 'ai' else ""

        # Task title display
        if todo['status'] == 'done':
            label = f":{color}[{priority_letter}] ~~{todo['title']}~~{robot_emoji}"
        else:
            label = f":{color}[{priority_letter}] {todo['title']}{robot_emoji}"

        # Clickable button for task selection
        is_selected = st.session_state.selected_task_id == todo['id']
        button_type = "primary" if is_selected else "secondary"

        if st.button(label, key=f"task_{filter_name}_{todo['id']}", use_container_width=True, type=button_type):
            st.session_state.selected_task_id = todo['id']
            st.rerun()


def _render_detail_panel(conn, task: dict):
    """Render detail panel with task info, editable form, and notes."""
    st.subheader("Task Details")

    # Source provenance
    if task['source'] == 'user':
        created_date = datetime.fromtimestamp(task['created_at'])
        st.caption(f":material/person: User-created on {humanize.naturaldate(created_date)}")
    else:  # AI-extracted
        source_url = get_source_url(task)
        if source_url:
            st.markdown(
                f"<a href='{source_url}' target='_blank' rel='noopener noreferrer'>"
                f":robot_face: AI-extracted from source</a>",
                unsafe_allow_html=True
            )
        else:
            st.caption(":robot_face: AI-extracted (source unavailable)")

    # Creation timestamp
    created_dt = datetime.fromtimestamp(task['created_at'])
    st.caption(f"Created: {created_dt.strftime('%Y-%m-%d %H:%M')}")

    st.divider()

    # Editable form
    with st.form("edit_task_form"):
        new_title = st.text_input("Title", value=task['title'])
        priority_options = ["high", "medium", "low"]
        current_idx = priority_options.index(task['priority'])
        new_priority = st.selectbox("Priority", priority_options, index=current_idx)

        if st.form_submit_button("Save Changes", use_container_width=True) and new_title:
            update_todo(conn, task['id'], title=new_title, priority=new_priority)
            st.rerun()

    # Status toggle and delete buttons (outside form)
    col_action1, col_action2 = st.columns(2)
    with col_action1:
        if task['status'] == 'pending':
            if st.button("Mark Complete", key="complete_btn", use_container_width=True):
                update_todo_status(conn, task['id'], "done")
                st.rerun()
        else:
            if st.button("Reopen", key="reopen_btn", use_container_width=True):
                update_todo_status(conn, task['id'], "pending")
                st.rerun()
    with col_action2:
        if st.button("Delete Task", key="delete_btn", use_container_width=True, type="secondary"):
            delete_todo(conn, task['id'])
            st.session_state.selected_task_id = None
            st.rerun()

    # Notes section
    st.divider()
    st.subheader("Notes")

    notes = list_notes(conn, task['id'])

    if notes:
        for note in notes:
            timestamp = datetime.fromtimestamp(note['created_at'])
            author_label = "You" if note['author'] == 'user' else "Rosie"

            with st.container(border=True):
                st.caption(f"{author_label} - {humanize.naturaltime(timestamp)}")
                st.write(note['content'])
    else:
        st.info("No notes yet. Add one below.")

    # Add note form
    with st.form("add_note_form", clear_on_submit=True):
        note_content = st.text_area("Add a note", label_visibility="collapsed", placeholder="Type your note...")
        if st.form_submit_button("Add Note", use_container_width=True) and note_content:
            add_note(conn, task['id'], note_content, author="user")
            st.rerun()
