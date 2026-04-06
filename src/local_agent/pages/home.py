"""Tile-based homepage for Rosie."""
import streamlit as st
from datetime import datetime
import humanize

from local_agent.storage.models import (
    get_sync_state, get_todo_counts,
    list_todos as db_list_todos,
    create_todo as db_create_todo,
)


def home_page():
    st.title("Rosie")

    # Import shared resources (cached, no circular import)
    from local_agent.resources import get_vector_store, get_services
    vector_store = get_vector_store()
    conn = get_services()[0]

    # --- Two-tile layout ---
    col1, col2 = st.columns(2, gap="medium")

    with col1:
        # Chat tile
        with st.container(height=200, border=True):
            st.subheader("Chat")
            # Show conversation count from session state
            message_count = len(st.session_state.get("messages", []))
            if message_count > 0:
                st.write(f"{message_count} conversations today")
            else:
                st.write("No conversations yet")
            if st.button("Start chatting", key="nav_chat", use_container_width=True):
                st.switch_page(st.session_state["_page_chat"])

    with col2:
        # Tasks tile
        with st.container(height=200, border=True):
            st.subheader("Tasks")
            pending_todos = db_list_todos(conn, status="pending")[:5]
            if pending_todos:
                for todo in pending_todos:
                    priority_icon = {"high": "🔴", "medium": "🟠", "low": "⚪"}
                    st.caption(f"{priority_icon.get(todo['priority'], '⚪')} {todo['title']}")
            else:
                st.write("No pending tasks")
            if st.button("View all tasks", key="nav_tasks", use_container_width=True):
                st.switch_page(st.session_state["_page_tasks"])

    # --- Quick actions row ---
    st.divider()
    action_cols = st.columns([2, 1, 1])

    with action_cols[0]:
        if st.button("Add Task", key="quick_add"):
            # Toggle task form visibility
            st.session_state["_show_add_task"] = not st.session_state.get("_show_add_task", False)

    # Handle Add Task with a form that appears after button click
    if st.session_state.get("_show_add_task", False):
        with st.form("home_add_task_form", clear_on_submit=True):
            new_task = st.text_input("New task", label_visibility="collapsed", placeholder="Enter task title...")
            submitted = st.form_submit_button("Add", use_container_width=True)
            if submitted and new_task:
                db_create_todo(conn, title=new_task, source="user")
                st.session_state["_show_add_task"] = False
                st.rerun()

    with action_cols[1]:
        sync_state = get_sync_state(conn)
        if sync_state['last_synced_at']:
            last_sync = datetime.fromtimestamp(sync_state['last_synced_at'])
            st.caption(f"Last synced: {humanize.naturaltime(last_sync)}")
        else:
            st.caption("Last synced: Never")

    with action_cols[2]:
        chunk_count = vector_store.count()
        st.metric("Indexed Chunks", chunk_count)
