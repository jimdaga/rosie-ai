"""Settings page with tabbed layout for integrations and preferences."""
import streamlit as st


def _render_status_badge(service: str, conn):
    """Render status badge for integration tab."""
    from local_agent.config import get_integration_enabled
    from local_agent.storage.models import get_credential

    enabled = get_integration_enabled(service)
    cred = get_credential(conn, service)

    if not enabled:
        color = "244, 67, 54"  # red
        label = "Disabled"
    elif cred is None:
        color = "128, 128, 128"  # gray
        label = "Not configured"
    else:
        color = "76, 175, 125"  # green
        label = "Connected"

    st.markdown(
        f'<span style="background: rgba({color}, 0.15); '
        f'border: 1px solid rgba({color}, 0.5); '
        f'border-radius: 999px; padding: 0.35rem 0.85rem; '
        f'font-size: 0.8rem; font-weight: 600;">{label}</span>',
        unsafe_allow_html=True
    )


def settings_page():
    """Render settings page with 5-tab layout."""
    st.title("Settings")
    st.caption("Configuration and system status")

    from local_agent.resources import get_services, get_mcp_client, get_vector_store
    from local_agent.config import (
        get_user_timezone, set_user_timezone,
        get_personality_text, set_personality_text,
        get_integration_enabled, set_integration_enabled
    )
    from local_agent.storage.models import save_credential, get_credential
    from local_agent.integrations.jira import test_jira_connection
    from local_agent.integrations.github import test_github_connection
    from zoneinfo import available_timezones
    from pathlib import Path

    vector_store = get_vector_store()
    conn, _calendar_service = get_services()
    mcp_client, _loop = get_mcp_client(conn, vector_store)

    # Create 5 tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "👤 User", "⚙️ General", "🎫 Jira", "🐙 GitHub", "🔵 Google"
    ])

    # --- Tab 1: User Preferences ---
    with tab1:
        st.subheader("User Preferences")

        # Timezone picker
        current_tz = str(get_user_timezone())
        common_tzs = [
            "US/Eastern", "US/Central", "US/Mountain", "US/Pacific",
            "Europe/London", "Europe/Berlin", "Asia/Tokyo", "Asia/Kolkata",
            "Australia/Sydney", "UTC",
        ]
        all_tzs = sorted(available_timezones())
        tz_options = [tz for tz in common_tzs if tz in all_tzs]
        for tz in all_tzs:
            if tz not in tz_options:
                tz_options.append(tz)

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

        st.divider()

        # Dark mode toggle
        _config_path = Path(__file__).parents[3] / ".streamlit" / "config.toml"
        _current = "light"
        if _config_path.exists():
            _config_text = _config_path.read_text()
            if 'base = "dark"' in _config_text:
                _current = "dark"

        theme = st.toggle("Dark mode", value=(_current == "dark"), key="theme_toggle")
        if theme and _current != "dark":
            import toml
            config = toml.loads(_config_path.read_text()) if _config_path.exists() else {}
            config.setdefault("theme", {})["base"] = "dark"
            _config_path.write_text(toml.dumps(config))
            st.info("Switched to dark mode. Refresh the page to apply.")
        elif not theme and _current == "dark":
            import toml
            config = toml.loads(_config_path.read_text()) if _config_path.exists() else {}
            config.get("theme", {}).pop("base", None)
            _config_path.write_text(toml.dumps(config))
            st.info("Switched to light mode. Refresh the page to apply.")

        st.divider()

        # Personality text area
        personality_text = st.text_area(
            "Chat Personality — Customize how Rosie responds to you",
            value=get_personality_text(),
            height=120,
            key="personality_text"
        )
        if st.button("Save Personality", key="save_personality"):
            set_personality_text(st.session_state.personality_text)
            st.success("Personality saved")

    # --- Tab 2: General (System Status) ---
    with tab2:
        st.subheader("System Status")

        # Rosie MCP server status (filter out gmail/calendar servers)
        st.markdown("**Rosie MCP Servers**")
        servers = mcp_client.connected_servers
        rosie_servers = [s for s in servers if 'gmail' not in s.lower() and 'calendar' not in s.lower()]
        if rosie_servers:
            for name in rosie_servers:
                st.success(f":material/check_circle: **{name}** — connected")
        else:
            st.warning("No Rosie MCP servers connected")

        st.divider()

        # Knowledge Base stats
        st.markdown("**Knowledge Base**")
        vector_count = vector_store.count()
        st.metric("Indexed Chunks", vector_count)

    # --- Tab 3: Jira Integration ---
    with tab3:
        st.subheader("Jira Integration")
        _render_status_badge("jira", conn)

        # Enable/disable toggle
        jira_enabled = st.toggle(
            "Enable Jira integration",
            value=get_integration_enabled("jira"),
            key="jira_toggle"
        )
        if jira_enabled != get_integration_enabled("jira"):
            set_integration_enabled("jira", jira_enabled)

        # Load existing credential
        existing_jira = get_credential(conn, "jira")

        # Form inputs
        server_url = st.text_input(
            "Jira Server URL",
            value=existing_jira.get("server_url", "") if existing_jira else "",
            placeholder="https://yourcompany.atlassian.net",
            disabled=not jira_enabled,
            key="jira_server_url"
        )
        email = st.text_input(
            "Jira Email",
            value=existing_jira.get("email", "") if existing_jira else "",
            disabled=not jira_enabled,
            key="jira_email"
        )

        # Token input with masked display hint
        token_help = "Get your token at https://id.atlassian.com/manage-profile/security/api-tokens"
        if existing_jira and existing_jira.get("token"):
            masked = existing_jira["token"][:4] + "****" + existing_jira["token"][-4:]
            token_help = f"Current token: {masked}. {token_help}"

        token = st.text_input(
            "API Token",
            type="password",
            disabled=not jira_enabled,
            key="jira_token",
            help=token_help
        )

        # Board/project filter
        project_key = st.text_input(
            "Board/Project Key",
            value=existing_jira.get("project_key", "") if existing_jira else "",
            placeholder="e.g., PROJ",
            disabled=not jira_enabled,
            key="jira_project_key",
            help="Optional: filter issues to a specific project"
        )

        # Save & Test button
        if st.button("Save & Test Connection", key="jira_save_test", disabled=not jira_enabled):
            email_val = st.session_state.jira_email
            token_val = st.session_state.jira_token
            server_val = st.session_state.jira_server_url
            project_val = st.session_state.jira_project_key

            # If token is empty, reuse existing
            if not token_val and existing_jira:
                token_val = existing_jira["token"]

            # Save credential
            save_credential(conn, "jira", {
                "email": email_val,
                "token": token_val,
                "server_url": server_val,
                "project_key": project_val
            })

            # Test connection
            try:
                display_name = test_jira_connection(email_val, token_val, server_val)
                st.success(f"✓ Connected as {display_name}")
            except Exception as e:
                st.error(f"⚠ Saved, but connection failed: {e}")

    # --- Tab 4: GitHub Integration ---
    with tab4:
        st.subheader("GitHub Integration")
        _render_status_badge("github", conn)

        # Enable/disable toggle
        github_enabled = st.toggle(
            "Enable GitHub integration",
            value=get_integration_enabled("github"),
            key="github_toggle"
        )
        if github_enabled != get_integration_enabled("github"):
            set_integration_enabled("github", github_enabled)

        # Load existing credential
        existing_gh = get_credential(conn, "github")

        # PAT input with masked display hint
        pat_help = "Generate at https://github.com/settings/tokens"
        if existing_gh and existing_gh.get("token"):
            masked = existing_gh["token"][:8] + "****" + existing_gh["token"][-4:]
            pat_help = f"Current token: {masked}. {pat_help}"

        pat = st.text_input(
            "Personal Access Token",
            type="password",
            disabled=not github_enabled,
            key="github_pat",
            help=pat_help
        )

        # Repos input
        repos = st.text_area(
            "Repositories to monitor",
            value=existing_gh.get("repos", "") if existing_gh else "",
            placeholder="owner/repo (one per line)",
            disabled=not github_enabled,
            key="github_repos",
            height=100
        )

        # Save & Test button
        if st.button("Save & Test Connection", key="github_save_test", disabled=not github_enabled):
            pat_val = st.session_state.github_pat
            repos_val = st.session_state.github_repos

            # If token is empty, reuse existing
            if not pat_val and existing_gh:
                pat_val = existing_gh["token"]

            # Save credential
            save_credential(conn, "github", {
                "token": pat_val,
                "repos": repos_val
            })

            # Test connection
            try:
                result = test_github_connection(pat_val)
                st.success(f"✓ Connected as {result['username']}")
            except Exception as e:
                st.error(f"⚠ Saved, but connection failed: {e}")

    # --- Tab 5: Google ---
    with tab5:
        st.subheader("Google Integration")

        # OAuth status
        user_info = st.session_state.get('_user_info', {})
        if user_info:
            st.success(f"✓ Connected via OAuth as {user_info.get('email', 'Unknown')}")
        else:
            st.info("Google OAuth managed externally")

        st.divider()

        # Gmail MCP server status
        st.markdown("**Gmail MCP Server**")
        gmail_servers = [s for s in mcp_client.connected_servers if 'gmail' in s.lower()]
        if gmail_servers:
            for name in gmail_servers:
                st.success(f":material/check_circle: **{name}** — connected")
        else:
            st.warning("No Gmail MCP server connected")

        st.divider()

        # Calendar MCP server status
        st.markdown("**Calendar MCP Server**")
        cal_servers = [s for s in mcp_client.connected_servers if 'calendar' in s.lower()]
        if cal_servers:
            for name in cal_servers:
                st.success(f":material/check_circle: **{name}** — connected")
        else:
            st.warning("No Calendar MCP server connected")
