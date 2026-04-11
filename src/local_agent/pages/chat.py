"""Chat page with AI assistant."""
import streamlit as st
from local_agent.query import QueryEngine

_ASSISTANT_AVATAR = "🤖"

_THINKING_HTML = """<div class="thinking-dots"><span>&bull;</span><span>&bull;</span><span>&bull;</span></div>
<style>
.thinking-dots {
    display: flex;
    align-items: center;
    gap: 0.15rem;
    min-height: 1.4rem;
    padding: 0.3rem 0 0.6rem 0;
    margin-bottom: 0.25rem;
}
.thinking-dots span {
    font-size: 1.2rem; font-weight: bold; opacity: 0;
    line-height: 1;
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
    return user_info.get('picture') or ":material/person:"


def chat_page():
    """Render chat page with assistant interface and stale data warning."""
    st.title("Chat")
    st.caption("Ask Rosie about your emails, meetings, and tasks")

    # Import shared resources (cached, no circular import)
    from local_agent.resources import get_vector_store, get_services, get_mcp_client
    vector_store = get_vector_store()
    conn, calendar_service = get_services()
    mcp_client, mcp_loop = get_mcp_client(conn, vector_store)

    user_info = st.session_state.get('_user_info', {})
    engine = QueryEngine(mcp_client=mcp_client, mcp_loop=mcp_loop, vector_store=vector_store, user_name=user_info.get('name'), user_email=user_info.get('email'))

    # Initialize session state for messages
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Restore conversation history from session state so Claude sees prior turns
    history = []
    msgs = st.session_state.messages
    for i in range(0, len(msgs) - 1, 2):
        if msgs[i]["role"] == "user" and msgs[i + 1]["role"] == "assistant":
            history.append((msgs[i]["content"], msgs[i + 1]["content"]))
    engine.conversation_history = history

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
                # Show meeting context pill above user message if applicable
                if message["role"] == "user" and message.get("meeting_context"):
                    ctx = message["meeting_context"]
                    st.markdown(
                        f"<div class='meeting-pill'>"
                        f"<span class='pill-icon'>📅</span>"
                        f"<span class='pill-time'>{ctx['time']}</span>"
                        f"<span class='pill-title'>{ctx['title']}</span>"
                        f"</div>",
                        unsafe_allow_html=True
                    )
                st.markdown(message["content"])

        # Attach meeting context to the most recent user message if available
        meeting_ctx = st.session_state.pop("_meeting_context", None)
        if meeting_ctx and st.session_state.messages:
            last_msg = st.session_state.messages[-1]
            if last_msg["role"] == "user" and "meeting_context" not in last_msg:
                last_msg["meeting_context"] = meeting_ctx
                st.rerun()  # Re-render to show the pill

        # Process pending query (from Quick Ask on dashboard OR regular chat input)
        pending = st.session_state.pop("_pending_query", None)
        if pending:
            with st.chat_message("assistant", avatar=_ASSISTANT_AVATAR):
                try:
                    import structlog
                    logger = structlog.get_logger()
                    thinking = st.empty()
                    thinking.markdown(_THINKING_HTML, unsafe_allow_html=True)
                    response_text = st.write_stream(engine.query(pending))
                    thinking.empty()
                    st.session_state.messages.append({"role": "assistant", "content": response_text})
                except Exception as e:
                    logger.error("chat_query_failed", error=str(e), error_type=type(e).__name__)
                    st.error(f"Something went wrong: {e}")
                    return
            # Rerun so the for loop re-renders the response via st.markdown.
            # Without this, the st.write_stream element lingers as a stale ghost
            # on the next user message.
            st.rerun()

        # Chat input — append message and rerun so the for loop renders it
        # before streaming the response (avoids stale-element ghost from prior st.write_stream)
        if prompt := st.chat_input("Ask about your team's work..."):
            st.session_state.messages.append({"role": "user", "content": prompt})
            st.session_state["_pending_query"] = prompt
            st.rerun()
