"""Chat page with AI assistant."""
import streamlit as st
from datetime import datetime, timedelta
import humanize
from local_agent.query import QueryEngine
from local_agent.storage.models import get_sync_state, get_todo_counts

_ASSISTANT_AVATAR = "🤖"

_THINKING_HTML = """<div class="thinking-dots"><span>.</span><span>.</span><span>.</span></div>
<style>
.thinking-dots span {
    font-size: 1.5rem; font-weight: bold; opacity: 0;
    animation: dot-fade 1.4s infinite;
}
.thinking-dots span:nth-child(2) { animation-delay: 0.2s; }
.thinking-dots span:nth-child(3) { animation-delay: 0.4s; }
@keyframes dot-fade {
    0%, 80%, 100% { opacity: 0; }
    40% { opacity: 1; }
}
</style>"""


def _get_user_avatar():
    """Get user avatar — Google profile photo if available, fallback to emoji."""
    user_info = st.session_state.get('_user_info', {})
    return user_info.get('picture') or "👤"


def chat_page():
    """Render chat page with assistant interface and stale data warning."""
    st.title("Chat")

    # Import shared resources (cached, no circular import)
    from local_agent.resources import get_vector_store, get_services, get_sync_daemon
    vector_store = get_vector_store()
    conn, gmail_service, docs_service, calendar_service = get_services()
    daemon = get_sync_daemon(vector_store, conn, gmail_service, docs_service, calendar_service)

    engine = QueryEngine(vector_store=vector_store, conn=conn, calendar_service=calendar_service)

    # Initialize session state for messages
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Stale data warning banner (chat page ONLY, per user decision)
    sync_state = get_sync_state(conn)
    if sync_state['last_synced_at']:
        last_sync = datetime.fromtimestamp(sync_state['last_synced_at'])
        time_since_sync = datetime.now() - last_sync
        if time_since_sync > timedelta(minutes=10):
            st.warning(
                f"Data may be stale. Last sync was {humanize.naturaltime(last_sync)}. "
                'Go to Settings to sync.',
                icon="\u26a0\ufe0f"
            )

    # Empty knowledge base guard
    chunk_count = vector_store.count()
    if chunk_count == 0:
        st.info('No indexed data found. Run "local-agent index" from your terminal to build the knowledge base.')
    else:
        # Display chat history (or welcome message if empty)
        if not st.session_state.messages:
            with st.chat_message("assistant", avatar=_ASSISTANT_AVATAR):
                user_info = st.session_state.get('_user_info', {})
                name = user_info.get('given_name', '')
                greeting = f"Hi {name}! " if name else "Hi! "
                st.markdown(
                    f"{greeting}I'm **Rosie**, your AI work assistant. Here's what I can help with:\n\n"
                    "- **Summarize** recent emails, docs, and team discussions\n"
                    "- **Find** information across your inbox and Google Docs\n"
                    "- **Manage tasks** — add, complete, or review your todo list\n"
                    "- **Check your calendar** — today's schedule, meeting prep, daily briefing\n"
                    "- **Surface action items** from emails and meeting notes\n\n"
                    "Try asking something like *\"What's on my plate today?\"* or *\"Summarize this week's emails.\"*"
                )

        for message in st.session_state.messages:
            avatar = _get_user_avatar() if message["role"] == "user" else _ASSISTANT_AVATAR
            with st.chat_message(message["role"], avatar=avatar):
                st.markdown(message["content"])

        # Process pending query from Quick Ask on dashboard
        pending = st.session_state.pop("_pending_query", None)
        if pending:
            # Message already appended by dashboard, just generate response
            with st.chat_message("assistant", avatar=_ASSISTANT_AVATAR):
                try:
                    import structlog
                    logger = structlog.get_logger()
                    old_counts = get_todo_counts(conn)
                    thinking = st.empty()
                    thinking.markdown(_THINKING_HTML, unsafe_allow_html=True)
                    response_text = st.write_stream(engine.query(pending))
                    thinking.empty()
                    st.session_state.messages.append({"role": "assistant", "content": response_text})
                    if get_todo_counts(conn) != old_counts:
                        st.rerun()
                except Exception as e:
                    logger.error("chat_query_failed", error=str(e), error_type=type(e).__name__)
                    st.error(f"Something went wrong: {e}")

        # Chat input and response
        if prompt := st.chat_input("Ask about your team's work..."):
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user", avatar=_get_user_avatar()):
                st.markdown(prompt)

            with st.chat_message("assistant", avatar=_ASSISTANT_AVATAR):
                try:
                    import structlog
                    logger = structlog.get_logger()
                    old_counts = get_todo_counts(conn)
                    thinking = st.empty()
                    thinking.markdown(_THINKING_HTML, unsafe_allow_html=True)
                    response_text = st.write_stream(engine.query(prompt))
                    thinking.empty()
                    st.session_state.messages.append({"role": "assistant", "content": response_text})
                    if get_todo_counts(conn) != old_counts:
                        st.rerun()
                except Exception as e:
                    logger.error("chat_query_failed", error=str(e), error_type=type(e).__name__)
                    st.error(f"Something went wrong: {e}")
