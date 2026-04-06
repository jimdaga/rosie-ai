"""Settings page with sync controls and configuration."""
import time
import streamlit as st
from local_agent.storage.models import update_sync_state
from local_agent.gmail.sync import sync_messages
from local_agent.indexing.orchestrator import run_indexing


def settings_page():
    """Render settings page with Sync Now and future config options."""
    st.title("Settings")

    from local_agent.resources import get_vector_store, get_services, get_sync_daemon
    vector_store = get_vector_store()
    conn, gmail_service, docs_service = get_services()
    daemon = get_sync_daemon(vector_store, conn, gmail_service, docs_service)

    # Sync Now button (moved from sidebar per user decision)
    st.subheader("Data Sync")
    if st.button("Sync Now", use_container_width=False):
        if daemon.is_sync_in_progress():
            st.warning("Sync already in progress")
        else:
            with st.spinner("Syncing..."):
                try:
                    sync_messages(gmail_service, conn)
                    result = run_indexing(conn, gmail_service, docs_service, vector_store)
                    update_sync_state(conn, int(time.time()), "")
                    st.success(
                        f"Indexed {result['email_chunks']} email + {result['doc_chunks']} doc chunks. "
                        "Last synced: a few seconds ago"
                    )
                    st.cache_resource.clear()
                    st.rerun()
                except Exception as e:
                    st.error(f"Sync failed: {e}")

    # Placeholder sections for future settings
    st.divider()
    st.subheader("Configuration")
    st.caption("Settings coming soon")
