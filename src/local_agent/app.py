"""Streamlit web chat UI for Rosie."""
import streamlit as st

# Page config must be first Streamlit command
st.set_page_config(
    page_title="Rosie",
    page_icon=None,
    layout="centered",
    initial_sidebar_state="expanded"
)

import os
from pathlib import Path
from dotenv import load_dotenv
from local_agent.query import QueryEngine
from local_agent.embeddings.vectorstore import VectorStore


@st.cache_resource
def get_engine():
    """Initialize QueryEngine and VectorStore as cached resources."""
    load_dotenv()
    data_dir = Path(os.getenv('LOCAL_AGENT_DATA_DIR', '~/.local-agent/data')).expanduser()
    chroma_path = str(data_dir / 'chroma_db')
    vector_store = VectorStore(persist_path=chroma_path)
    return QueryEngine(vector_store=vector_store), vector_store


# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []

# Main heading
st.title("Rosie")

# Get engine and vector store
engine, vector_store = get_engine()

# Sidebar
with st.sidebar:
    st.header("Knowledge Base")
    chunk_count = vector_store.count()
    st.metric("Indexed Chunks", chunk_count)

    if st.button("Sync Now"):
        with st.spinner("Syncing..."):
            try:
                from local_agent.auth.oauth import get_credentials
                from local_agent.gmail.client import build_gmail_service
                from local_agent.gdocs.client import build_docs_service
                from local_agent.storage.database import get_db_connection, init_schema
                from local_agent.indexing.orchestrator import run_indexing

                load_dotenv()
                data_dir = Path(os.getenv('LOCAL_AGENT_DATA_DIR', '~/.local-agent/data')).expanduser()
                secrets_path = Path(os.getenv('GOOGLE_CLIENT_SECRETS_PATH', 'credentials.json'))
                token_path = data_dir / 'token.json'
                db_path = data_dir / 'emails.db'

                creds = get_credentials(secrets_path, token_path)
                gmail_service = build_gmail_service(creds)
                docs_service = build_docs_service(creds)
                conn = get_db_connection(db_path)
                init_schema(conn)

                result = run_indexing(conn, gmail_service, docs_service, vector_store)
                conn.close()
                st.success(f"Indexed {result['email_chunks']} email + {result['doc_chunks']} doc chunks")
                st.cache_resource.clear()
                st.rerun()
            except Exception as e:
                st.error(f"Sync failed: {e}")

# Empty knowledge base guard
if chunk_count == 0:
    st.info('No indexed data found. Run "local-agent index" from your terminal to build the knowledge base.')
else:
    # Display chat history
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Chat input and response
    if prompt := st.chat_input("Ask about your team's work..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            try:
                response_text = st.write_stream(engine.query(prompt))
                st.session_state.messages.append({"role": "assistant", "content": response_text})
            except Exception as e:
                st.error(f"Something went wrong while generating a response. Try again.")

    # Sync conversation history to engine
    engine.conversation_history = [
        (st.session_state.messages[i]["content"], st.session_state.messages[i+1]["content"])
        for i in range(0, len(st.session_state.messages) - 1, 2)
    ]
