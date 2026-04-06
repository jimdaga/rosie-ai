"""Tasks page with full task management."""
import streamlit as st
from local_agent.storage.models import (
    get_todo_counts, list_todos as db_list_todos,
    create_todo as db_create_todo, update_todo_status, delete_todo
)


def tasks_page():
    """Render tasks page with add/complete/delete functionality."""
    st.title("Tasks")

    from local_agent.resources import get_services
    conn = get_services()[0]

    todo_counts = get_todo_counts(conn)
    st.subheader(f"{todo_counts['pending']} pending")

    # Quick add form at top
    with st.form("add_task_form", clear_on_submit=True):
        new_task = st.text_input("New task", label_visibility="collapsed", placeholder="Add a task...")
        if st.form_submit_button("Add Task", use_container_width=True) and new_task:
            db_create_todo(conn, title=new_task, source="user")
            st.rerun()

    st.divider()

    # Show all tasks
    all_todos = db_list_todos(conn)
    if not all_todos:
        st.info("No tasks yet. Add one above!")
    else:
        for todo in all_todos:
            col1, col2 = st.columns([0.85, 0.15])
            with col1:
                if todo['status'] == 'done':
                    st.markdown(f"~~{todo['title']}~~")
                else:
                    priority_colors = {"high": "red", "medium": "orange", "low": "gray"}
                    color = priority_colors.get(todo['priority'], 'gray')
                    source_icon = " 🤖" if todo['source'] == 'ai' else ""
                    done = st.checkbox(
                        f":{color}[{todo['priority'][0].upper()}] {todo['title']}{source_icon}",
                        key=f"todo_{todo['id']}",
                    )
                    if done:
                        update_todo_status(conn, todo['id'], "done")
                        st.rerun()
            with col2:
                if st.button("🗑", key=f"del_{todo['id']}"):
                    delete_todo(conn, todo['id'])
                    st.rerun()
