"""Chat page with AI assistant."""
import streamlit as st
from datetime import datetime, timedelta
import humanize
from local_agent.query import QueryEngine
from local_agent.storage.models import get_sync_state, get_todo_counts

# Blue background for assistant avatar, subtle style for user
_CHAT_CSS = """
<style>
/* Assistant avatar — blue background */
div[data-testid="stChatMessage"]:has(div[aria-label="Chat message from assistant"]) > div:first-child {
    background-color: #4A90D9 !important;
    border-radius: 0.5rem;
}
</style>
"""

_USER_AVATAR = "👤"
_ASSISTANT_AVATAR = "🤖"


def chat_page():
    """Render chat page with assistant interface and stale data warning."""
    st.markdown(_CHAT_CSS, unsafe_allow_html=True)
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
        # Display chat history
        for message in st.session_state.messages:
            avatar = _USER_AVATAR if message["role"] == "user" else _ASSISTANT_AVATAR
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
                    response_text = st.write_stream(engine.query(pending))
                    st.session_state.messages.append({"role": "assistant", "content": response_text})
                    if get_todo_counts(conn) != old_counts:
                        st.rerun()
                except Exception as e:
                    logger.error("chat_query_failed", error=str(e), error_type=type(e).__name__)
                    st.error(f"Something went wrong: {e}")

        # Chat input and response
        if prompt := st.chat_input("Ask about your team's work..."):
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user", avatar=_USER_AVATAR):
                st.markdown(prompt)

            with st.chat_message("assistant", avatar=_ASSISTANT_AVATAR):
                try:
                    import structlog
                    logger = structlog.get_logger()
                    old_counts = get_todo_counts(conn)
                    response_text = st.write_stream(engine.query(prompt))
                    st.session_state.messages.append({"role": "assistant", "content": response_text})
                    if get_todo_counts(conn) != old_counts:
                        st.rerun()
                except Exception as e:
                    logger.error("chat_query_failed", error=str(e), error_type=type(e).__name__)
                    st.error(f"Something went wrong: {e}")
