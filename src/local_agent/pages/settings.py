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

    # Sync Now section
    st.subheader("Data Sync")

    status = daemon.manual_sync_status

    if status == "running":
        elapsed = int(time.time() - (daemon.manual_sync_started_at or time.time()))
        st.info(f":material/sync: Sync in progress... ({elapsed}s elapsed)", icon=None)
        # Auto-refresh every 2 seconds to update the elapsed time
        time.sleep(2)
        st.rerun()

    elif status == "success":
        result = daemon.manual_sync_result or {}
        st.success(
            f"Indexed {result.get('email_chunks', 0)} email + "
            f"{result.get('doc_chunks', 0)} doc chunks. "
            "Last synced: a few seconds ago"
        )
        daemon.clear_manual_status()
        st.cache_resource.clear()

    elif status == "error":
        error_msg = daemon.manual_sync_error or "Unknown error"
        if "accessNotConfigured" in error_msg or "has not been used in project" in error_msg:
            st.error("Gmail API is not enabled for this project. Enable it in the [Google Cloud Console](https://console.cloud.google.com/apis/library/gmail.googleapis.com) and try again.")
        elif "403" in error_msg or "forbidden" in error_msg.lower():
            st.error("Access denied. Check your Google Cloud project permissions.")
        elif "401" in error_msg or "invalid_grant" in error_msg.lower():
            st.error("Authentication expired. Re-authorize below to reconnect.")
        elif "SSLError" in error_msg or "ssl" in error_msg.lower():
            st.warning("Sync interrupted by a network error. Please try again.")
        else:
            st.error(f"Sync failed: {error_msg}")
        daemon.clear_manual_status()

    if st.button(":material/sync: Sync Now", type="primary", disabled=(status == "running")):
        def do_sync():
            sync_messages(gmail_service, conn)
            result = run_indexing(conn, gmail_service, docs_service, vector_store)
            update_sync_state(conn, int(time.time()), "")
            return result

        started = daemon.trigger_manual_sync(do_sync)
        if not started:
            st.warning("Sync already in progress")
        else:
            st.rerun()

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
