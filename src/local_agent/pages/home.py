"""Dashboard page for Rosie — KubeOpenCode-inspired layout."""
import streamlit as st
from datetime import datetime
import humanize

from local_agent.storage.models import (
    get_sync_state, get_todo_counts,
    list_todos as db_list_todos,
    create_todo as db_create_todo,
)

SUGGESTED_QUESTIONS = [
    "Team discussions this week",
    "Recent emails about deadlines",
    "Action items from meetings",
]


def home_page():
    from local_agent.resources import get_vector_store, get_services
    vector_store = get_vector_store()
    conn = get_services()[0]

    # --- Header row: title + New Task button on same line ---
    title_col, btn_col = st.columns([4, 1], vertical_alignment="center")
    with title_col:
        st.title("Dashboard")
        st.caption("Overview of your knowledge base and tasks")
    with btn_col:
        if st.button(
            ":material/add: New Task",
            key="new_task_btn",
            type="primary",
            use_container_width=True,
        ):
            st.session_state["_show_add_task"] = True

    # New Task form (appears below header when triggered)
    if st.session_state.get("_show_add_task", False):
        with st.form("home_add_task_form", clear_on_submit=True):
            new_task = st.text_input("New task", label_visibility="collapsed", placeholder="Enter task title...")
            col_submit, col_cancel, _ = st.columns([1, 1, 4])
            with col_submit:
                if st.form_submit_button("Add", use_container_width=True, type="primary") and new_task:
                    db_create_todo(conn, title=new_task, source="user")
                    st.session_state["_show_add_task"] = False
                    st.rerun()
            with col_cancel:
                if st.form_submit_button("Cancel", use_container_width=True):
                    st.session_state["_show_add_task"] = False
                    st.rerun()

    # --- Stat cards row ---
    todo_counts = get_todo_counts(conn)
    sync_state = get_sync_state(conn)
    chunk_count = vector_store.count()

    if sync_state['last_synced_at']:
        last_sync = datetime.fromtimestamp(sync_state['last_synced_at'])
        sync_display = humanize.naturaltime(last_sync)
    else:
        sync_display = "Never"

    s1, s2, s3, s4 = st.columns(4, gap="medium")
    for col, label, value in [
        (s1, "INDEXED CHUNKS", str(chunk_count)),
        (s2, "LAST SYNCED", sync_display),
        (s3, "PENDING TASKS", str(todo_counts['pending'])),
        (s4, "COMPLETED", str(todo_counts['done'])),
    ]:
        with col:
            with st.container(border=True):
                st.caption(label)
                st.markdown(f"<span style='font-size:1.5rem;font-weight:600;color:var(--text-color);'>{value}</span>",
                            unsafe_allow_html=True)

    st.write("")

    # --- Quick Ask + Recent Tasks cards ---
    col_ask, col_tasks = st.columns([2, 1], gap="medium")

    with col_ask:
        with st.container(border=True):
            _qa_l, _qa_r = st.columns([4, 1])
            with _qa_l:
                st.markdown("**Quick Ask**")
            with _qa_r:
                if st.button("Full chat →", key="nav_chat", type="tertiary"):
                    st.switch_page(st.session_state["_page_chat"])

            quick_q = st.text_input(
                "Ask a question",
                label_visibility="collapsed",
                placeholder="Ask about your team's work...",
                key="dashboard_quick_ask",
            )
            if quick_q:
                _navigate_to_chat(quick_q)

            # Suggested questions as compact chips
            chip_cols = st.columns(len(SUGGESTED_QUESTIONS))
            for i, q in enumerate(SUGGESTED_QUESTIONS):
                with chip_cols[i]:
                    if st.button(f":material/chat: {q}", key=f"suggest_{i}", use_container_width=True):
                        _navigate_to_chat(q)

    with col_tasks:
        with st.container(border=True):
            _rt_l, _rt_r = st.columns([3, 2])
            with _rt_l:
                st.markdown("**Recent Tasks**")
            with _rt_r:
                if st.button("View all →", key="nav_tasks", type="tertiary"):
                    st.session_state.selected_task_id = None
                    st.switch_page(st.session_state["_page_tasks"])

            pending_todos = db_list_todos(conn, status="pending")[:5]
            if pending_todos:
                for todo in pending_todos:
                    priority_colors = {"high": "red", "medium": "orange", "low": "gray"}
                    color = priority_colors.get(todo['priority'], 'gray')
                    source_icon = " :robot_face:" if todo['source'] == 'ai' else ""
                    st.markdown(f":{color}[**{todo['priority'][0].upper()}**] &nbsp; {todo['title']}{source_icon}")
            else:
                st.markdown(
                    "<div style='text-align: center; opacity: 0.5; padding: 1rem 0;'>"
                    "No tasks yet.</div>",
                    unsafe_allow_html=True,
                )



def _navigate_to_chat(question: str):
    """Store question in session state and navigate to chat page."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    st.session_state.messages.append({"role": "user", "content": question})
    st.session_state["_pending_query"] = question
    st.switch_page(st.session_state["_page_chat"])
