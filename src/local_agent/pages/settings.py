"""Settings page with sync controls and configuration."""
import streamlit as st


def settings_page():
    """Render settings page with configuration options."""
    st.title("Settings")

    from local_agent.resources import get_services, get_mcp_client, get_vector_store
    vector_store = get_vector_store()
    conn, _calendar_service = get_services()
    mcp_client, _loop = get_mcp_client(conn, vector_store)

    # MCP Server Status
    st.subheader("MCP Servers")
    servers = mcp_client.connected_servers
    if servers:
        for name in servers:
            st.success(f":material/check_circle: **{name}** — connected")
    else:
        st.warning("No MCP servers connected")

    # RAG Stats
    st.divider()
    st.subheader("Knowledge Base")
    vector_count = vector_store.count()
    st.metric("Indexed Chunks", vector_count)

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
