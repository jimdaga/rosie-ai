"""Settings page with sync controls and configuration."""
import streamlit as st


def settings_page():
    """Render settings page with configuration options."""
    st.title("Settings")
    st.caption("Configuration and system status")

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

    # Timezone
    st.divider()
    st.subheader("Timezone")
    from local_agent.config import get_user_timezone, set_user_timezone
    from zoneinfo import available_timezones

    current_tz = str(get_user_timezone())
    # Common US timezones first, then all others
    common_tzs = [
        "US/Eastern", "US/Central", "US/Mountain", "US/Pacific",
        "Europe/London", "Europe/Berlin", "Asia/Tokyo", "Asia/Kolkata",
        "Australia/Sydney", "UTC",
    ]
    all_tzs = sorted(available_timezones())
    # Build ordered list: common first (if valid), then rest
    tz_options = [tz for tz in common_tzs if tz in all_tzs]
    for tz in all_tzs:
        if tz not in tz_options:
            tz_options.append(tz)

    # Find current index
    try:
        current_idx = tz_options.index(current_tz)
    except ValueError:
        current_idx = 0

    selected_tz = st.selectbox(
        "Your timezone (used for calendar day boundaries)",
        options=tz_options,
        index=current_idx,
        key="tz_select",
    )
    if selected_tz != current_tz:
        set_user_timezone(selected_tz)
        st.success(f"Timezone updated to {selected_tz}")
        st.cache_resource.clear()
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
