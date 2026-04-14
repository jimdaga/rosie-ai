"""Chat page with AI assistant and conversation history sidebar."""
import json
from datetime import datetime, timedelta

import streamlit as st
import structlog

from local_agent.query import QueryEngine
from local_agent.storage.models import (
    create_conversation,
    delete_conversation,
    get_conversation_messages,
    insert_chat_message,
    list_conversations,
    update_conversation_title,
)

logger = structlog.get_logger()

_ASSISTANT_AVATAR = "\U0001f916"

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

_CHAT_SIDEBAR_CSS = """<style>
/* Chat history sidebar: remove border/shadow from the scrollable container */
.chat-history-scroll [data-testid="stVerticalBlockBorderWrapper"] {
    border: none !important;
    box-shadow: none !important;
    padding: 0 !important;
}
.chat-history-scroll {
    border-left: 1px solid rgba(128, 128, 128, 0.2);
    padding-left: 0.5rem;
}
</style>"""


def _get_user_avatar():
    """Get user avatar — Google profile photo if available, fallback to emoji."""
    user_info = st.session_state.get('_user_info', {})
    return user_info.get('picture') or ":material/person:"


def _date_label(unix_ts: int) -> str:
    """Return 'Today', 'Yesterday', or a date string for grouping."""
    dt = datetime.fromtimestamp(unix_ts)
    today = datetime.now().date()
    if dt.date() == today:
        return "Today"
    if dt.date() == today - timedelta(days=1):
        return "Yesterday"
    return dt.strftime("%b %d")


def _load_conversation(conn, conversation_id: int):
    """Load a conversation's messages into session state."""
    msgs = get_conversation_messages(conn, conversation_id)
    st.session_state.messages = [
        {
            "role": m["role"],
            "content": m["content"],
            **({"meeting_context": json.loads(m["meeting_context"])} if m.get("meeting_context") else {}),
        }
        for m in msgs
    ]
    st.session_state.active_conversation_id = conversation_id


def _render_sidebar(conn, user_email: str):
    """Render the conversation history sidebar in a scrollable container."""
    col_new, col_close = st.columns([4, 1])
    with col_new:
        if st.button(":material/add: New Chat", use_container_width=True, type="primary"):
            st.session_state.messages = []
            st.session_state.active_conversation_id = None
            st.rerun()
    with col_close:
        if st.button(":material/close:", key="toggle_sidebar_close", type="tertiary"):
            st.session_state.chat_sidebar_visible = False
            st.rerun()

    conversations = list_conversations(conn, user_email)
    if not conversations:
        st.caption("No conversations yet")
        return

    active_id = st.session_state.get("active_conversation_id")

    # Group by date label
    groups: dict[str, list[dict]] = {}
    for conv in conversations:
        label = _date_label(conv["updated_at"])
        groups.setdefault(label, []).append(conv)

    # Scrollable conversation list
    with st.container(height=500):
        for label, convos in groups.items():
            st.caption(label)
            for conv in convos:
                title = conv["title"] or "New chat"
                is_active = conv["id"] == active_id

                col_item, col_del = st.columns([5, 1])
                with col_item:
                    display = f":material/chat: **{title}**" if is_active else title
                    if st.button(
                        display,
                        key=f"conv_{conv['id']}",
                        use_container_width=True,
                        type="tertiary",
                    ):
                        _load_conversation(conn, conv["id"])
                        st.rerun()
                with col_del:
                    if st.button(
                        ":material/delete:",
                        key=f"del_{conv['id']}",
                        type="tertiary",
                    ):
                        delete_conversation(conn, conv["id"])
                        if active_id == conv["id"]:
                            st.session_state.messages = []
                            st.session_state.active_conversation_id = None
                        st.rerun()


def chat_page():
    """Render chat page with conversation sidebar and assistant interface."""
    # Inject sidebar CSS
    st.markdown(_CHAT_SIDEBAR_CSS, unsafe_allow_html=True)

    # Import shared resources (cached, no circular import)
    from local_agent.resources import get_vector_store, get_services, get_mcp_client
    vector_store = get_vector_store()
    conn, calendar_service = get_services()
    mcp_client, mcp_loop = get_mcp_client(conn, vector_store)

    user_info = st.session_state.get('_user_info', {})
    user_email = user_info.get('email', '')
    engine = QueryEngine(
        mcp_client=mcp_client,
        mcp_loop=mcp_loop,
        vector_store=vector_store,
        user_name=user_info.get('name'),
        user_email=user_email,
    )

    # Initialize session state
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "active_conversation_id" not in st.session_state:
        st.session_state.active_conversation_id = None
    if "chat_sidebar_visible" not in st.session_state:
        st.session_state.chat_sidebar_visible = False

    # Quick Ask from dashboard/calendar always starts a fresh conversation
    if st.session_state.get("_pending_query") and st.session_state.get("_quick_ask"):
        st.session_state.pop("_quick_ask")
        st.session_state.active_conversation_id = None

    # Title row with history toggle button
    title_col, toggle_col = st.columns([6, 1])
    with title_col:
        st.title("Chat")
    with toggle_col:
        if not st.session_state.chat_sidebar_visible:
            if st.button(":material/history:", key="toggle_sidebar_open", type="tertiary", help="Chat history"):
                st.session_state.chat_sidebar_visible = True
                st.rerun()
    st.caption("Ask Rosie about your emails, meetings, and tasks")

    # Sidebar on right, hidden by default
    if st.session_state.chat_sidebar_visible:
        chat_col, sidebar_col = st.columns([3, 1])
        with sidebar_col:
            st.markdown('<div class="chat-history-scroll">', unsafe_allow_html=True)
            _render_sidebar(conn, user_email)
            st.markdown('</div>', unsafe_allow_html=True)
        chat_ctx = chat_col
    else:
        chat_ctx = st.container()

    with chat_ctx:

        # Restore conversation history for Claude context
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
            # Display welcome or chat history
            if not st.session_state.messages:
                with st.chat_message("assistant", avatar=_ASSISTANT_AVATAR):
                    name = user_info.get('given_name', '')
                    greeting = f"Hi {name}! " if name else "Hi! "
                    st.markdown(
                        f"{greeting}I'm **Rosie**, your AI work assistant. Here's what I can help with:\n\n"
                        "- **Summarize** recent emails, docs, and team discussions\n"
                        "- **Find** information across your inbox and Google Docs\n"
                        "- **Manage tasks** \u2014 add, complete, or review your todo list\n"
                        "- **Check your calendar** \u2014 today's schedule, meeting prep, daily briefing\n"
                        "- **Surface action items** from emails and meeting notes\n\n"
                        "Try asking something like *\"What's on my plate today?\"* or *\"Summarize this week's emails.\"*"
                    )

            for message in st.session_state.messages:
                avatar = _get_user_avatar() if message["role"] == "user" else _ASSISTANT_AVATAR
                with st.chat_message(message["role"], avatar=avatar):
                    if message["role"] == "user" and message.get("meeting_context"):
                        ctx = message["meeting_context"]
                        st.markdown(
                            f"<div class='meeting-pill'>"
                            f"<span class='pill-icon'>\U0001f4c5</span>"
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
                    st.rerun()

            # Process pending query
            pending = st.session_state.pop("_pending_query", None)
            if pending:
                is_retry = "_retry_conversation_id" in st.session_state
                retry_conv_id = st.session_state.pop("_retry_conversation_id", None)

                if is_retry and retry_conv_id:
                    # Retry: reuse existing conversation, user message already persisted
                    active_id = retry_conv_id
                    st.session_state.active_conversation_id = active_id
                else:
                    # New query: create conversation and persist user message
                    active_id = st.session_state.active_conversation_id
                    if active_id is None:
                        title = pending[:50] + ("..." if len(pending) > 50 else "")
                        active_id = create_conversation(conn, user_email, title=title)
                        st.session_state.active_conversation_id = active_id

                    meeting_ctx_json = None
                    if st.session_state.messages and st.session_state.messages[-1].get("meeting_context"):
                        meeting_ctx_json = json.dumps(st.session_state.messages[-1]["meeting_context"])
                    insert_chat_message(conn, active_id, "user", pending, meeting_context=meeting_ctx_json)

                with st.chat_message("assistant", avatar=_ASSISTANT_AVATAR):
                    try:
                        thinking = st.empty()
                        thinking.markdown(_THINKING_HTML, unsafe_allow_html=True)
                        response_text = st.write_stream(engine.query(pending))
                        thinking.empty()
                        st.session_state.messages.append({"role": "assistant", "content": response_text})

                        # Persist assistant message
                        insert_chat_message(conn, active_id, "assistant", response_text)

                        # Generate better title after first exchange
                        if len(st.session_state.messages) == 2:
                            try:
                                better_title = engine.generate_title(pending, response_text)
                                if better_title:
                                    update_conversation_title(conn, active_id, better_title)
                            except Exception:
                                logger.warning("title_generation_failed", exc_info=True)

                    except Exception as e:
                        logger.error("chat_query_failed", error=str(e), error_type=type(e).__name__)
                        thinking.empty()
                        err_msg = str(e).lower()
                        if any(kw in err_msg for kw in ("401", "403", "invalid_grant", "token", "expired", "auth", "credential", "refresh")):
                            st.warning("Google authorization may have expired. Re-authorize in Settings, then retry.")
                        else:
                            st.error(f"Something went wrong: {e}")
                        st.session_state["_failed_query"] = pending
                        st.session_state["_failed_conversation_id"] = active_id
                        return
                st.rerun()

    # Retry button for failed queries (shown outside chat context so it's always visible)
    if "_failed_query" in st.session_state:
        if st.button(":material/refresh: Retry", key="retry_failed_query", type="primary"):
            st.session_state["_pending_query"] = st.session_state.pop("_failed_query")
            st.session_state["_retry_conversation_id"] = st.session_state.pop("_failed_conversation_id", None)
            st.rerun()

    # Chat input at page level (outside columns) so it sticks to bottom
    if prompt := st.chat_input("Ask about your team's work..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        st.session_state["_pending_query"] = prompt
        # Clear any lingering failed state
        st.session_state.pop("_failed_query", None)
        st.session_state.pop("_failed_conversation_id", None)
        st.rerun()
