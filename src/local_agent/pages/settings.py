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
    conn, gmail_service, docs_service, _calendar_service = get_services()
    daemon = get_sync_daemon(vector_store, conn, gmail_service, docs_service)

    # Sync Now button (moved from sidebar per user decision)
    st.subheader("Data Sync")
    if st.button(":material/sync: Sync Now", type="primary"):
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
                    msg = str(e)
                    if "accessNotConfigured" in msg or "has not been used in project" in msg:
                        st.error("Gmail API is not enabled for this project. Enable it in the [Google Cloud Console](https://console.cloud.google.com/apis/library/gmail.googleapis.com) and try again.")
                    elif "403" in msg or "forbidden" in msg.lower():
                        st.error("Access denied. Check your Google Cloud project permissions.")
                    elif "401" in msg or "invalid_grant" in msg.lower():
                        st.error("Authentication expired. Re-authorize below to reconnect.")
                    elif "SSLError" in msg or "ssl" in msg.lower():
                        st.warning("Sync interrupted by a network error. Please try again.")
                    else:
                        st.error(f"Sync failed: {type(e).__name__}: {e.args[0] if e.args else e}")

    # Theme toggle
    st.divider()
    st.subheader("Appearance")
    from pathlib import Path
    _config_path = Path(__file__).parents[3] / ".streamlit" / "config.toml"

    # Read current theme
    _current = "light"
    if _config_path.exists():
        _config_text = _config_path.read_text()
        if 'base = "dark"' in _config_text:
            _current = "dark"

    theme = st.toggle("Dark mode", value=(_current == "dark"), key="theme_toggle")
    if theme and _current != "dark":
        # Switch to dark
        import toml
        config = toml.loads(_config_path.read_text()) if _config_path.exists() else {}
        config.setdefault("theme", {})["base"] = "dark"
        _config_path.write_text(toml.dumps(config))
        st.info("Switched to dark mode. Refresh the page to apply.")
    elif not theme and _current == "dark":
        # Switch to light
        import toml
        config = toml.loads(_config_path.read_text()) if _config_path.exists() else {}
        config.get("theme", {}).pop("base", None)
        _config_path.write_text(toml.dumps(config))
        st.info("Switched to light mode. Refresh the page to apply.")
