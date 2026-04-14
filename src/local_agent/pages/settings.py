"""Settings page with tabbed layout for integrations and preferences."""
import streamlit as st


@st.dialog("New Quick Prompt")
def _add_prompt_dialog():
    """Modal dialog for adding a new quick prompt."""
    from local_agent.config import add_quick_prompt

    st.text_input(
        "Summary",
        placeholder="Short label shown on Dashboard",
        key="dlg_prompt_summary",
    )
    st.text_area(
        "Prompt",
        placeholder="Full prompt sent to chat (can be detailed)",
        key="dlg_prompt_text",
        height=120,
    )

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Add", type="primary", use_container_width=True):
            text = st.session_state.dlg_prompt_text.strip()
            summary = st.session_state.dlg_prompt_summary.strip()
            if text:
                add_quick_prompt(text, source="user", summary=summary)
                st.rerun()
            else:
                st.warning("Prompt text is required.")
    with col2:
        if st.button("Cancel", use_container_width=True):
            st.rerun()


@st.dialog("Edit Quick Prompt")
def _edit_prompt_dialog(index: int, prompt: dict):
    """Modal dialog for editing an existing quick prompt."""
    from local_agent.config import update_quick_prompt

    summary = prompt.get("summary") or prompt["text"]

    st.text_input(
        "Summary",
        value=summary,
        key="dlg_edit_summary",
    )
    st.text_area(
        "Prompt",
        value=prompt["text"],
        key="dlg_edit_text",
        height=120,
    )

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Save", type="primary", use_container_width=True):
            text = st.session_state.dlg_edit_text.strip()
            new_summary = st.session_state.dlg_edit_summary.strip()
            if text:
                update_quick_prompt(index, summary=new_summary or text, text=text)
                st.rerun()
            else:
                st.warning("Prompt text is required.")
    with col2:
        if st.button("Cancel", use_container_width=True):
            st.rerun()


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


def _render_mcp_card(name: str, tool_count: int, detail: str = ""):
    """Render a styled MCP server status card."""
    detail_text = detail or f"{tool_count} tools available"
    st.markdown(
        f'<div class="mcp-server-card">'
        f'<div class="mcp-server-header">'
        f'<span class="mcp-dot active"></span>'
        f'<span class="mcp-name">{name}</span>'
        f'<span class="mcp-badge active">Active</span>'
        f'</div>'
        f'<div class="mcp-server-detail">{detail_text}</div>'
        f'</div>',
        unsafe_allow_html=True
    )


def _render_mcp_card_inactive(name: str, detail: str = ""):
    """Render a styled MCP server card in inactive state."""
    st.markdown(
        f'<div class="mcp-server-card inactive">'
        f'<div class="mcp-server-header">'
        f'<span class="mcp-dot inactive"></span>'
        f'<span class="mcp-name">{name}</span>'
        f'<span class="mcp-badge inactive">Inactive</span>'
        f'</div>'
        f'<div class="mcp-server-detail">{detail}</div>'
        f'</div>',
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
        get_integration_enabled, set_integration_enabled,
        get_quick_prompts, set_quick_prompts, remove_quick_prompt
    )
    from local_agent.storage.models import save_credential, get_credential
    from local_agent.integrations.jira import test_jira_connection
    from local_agent.integrations.github import test_github_connection
    from zoneinfo import available_timezones
    from pathlib import Path

    vector_store = get_vector_store()
    conn, _calendar_service = get_services()
    mcp_client, _loop = get_mcp_client(conn, vector_store)

    # Create 5 tabs with Material icons (consistent with sidebar nav)
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        ":material/person: User",
        ":material/tune: General",
        ":material/work: Jira",
        ":material/code: GitHub",
        ":material/cloud: Google"
    ])

    # --- Tab 1: User Preferences ---
    with tab1:
        st.markdown("<div class='section-divider'>Preferences</div>", unsafe_allow_html=True)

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
            "Timezone",
            options=tz_options,
            index=current_idx,
            key="tz_select",
            help="Used for calendar day boundaries and scheduling"
        )
        if selected_tz != current_tz:
            set_user_timezone(selected_tz)
            st.success(f"Timezone updated to {selected_tz}")
            st.cache_resource.clear()
            st.rerun()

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

        st.markdown("<div class='section-divider'>Chat Personality</div>", unsafe_allow_html=True)

        st.markdown(
            "<p style='font-size: 0.85rem; opacity: 0.5; margin-bottom: 0.75rem;'>"
            "Customize how Rosie responds &mdash; tone, style, and focus areas.</p>",
            unsafe_allow_html=True
        )

        personality_text = st.text_area(
            "Chat Personality",
            value=get_personality_text(),
            height=120,
            key="personality_text",
            label_visibility="collapsed"
        )
        if st.button("Save Personality", key="save_personality", type="primary"):
            set_personality_text(st.session_state.personality_text)
            st.success("Personality saved")

        _qa_label, _qa_btn = st.columns([4, 1], vertical_alignment="center")
        with _qa_label:
            st.markdown("<div class='section-divider'>Quick Ask Prompts</div>", unsafe_allow_html=True)
        with _qa_btn:
            if st.button(":material/add: Add", key="add_prompt_btn", type="primary"):
                _add_prompt_dialog()

        st.markdown(
            "<p style='font-size: 0.85rem; opacity: 0.5; margin-bottom: 0.75rem;'>"
            "Manage the suggested prompts shown on the Dashboard.</p>",
            unsafe_allow_html=True
        )

        prompts = get_quick_prompts()

        for i, prompt in enumerate(prompts):
            summary = prompt.get("summary") or prompt["text"]
            source_badge = ""
            if prompt.get("source") == "ai":
                source_badge = (
                    '<span style="font-size:0.7rem;background:rgba(91,164,181,0.12);'
                    'color:var(--accent-teal);padding:2px 8px;border-radius:999px;'
                    'border:1px solid rgba(91,164,181,0.25);margin-left:0.5rem;">AI</span>'
                )

            with st.container(border=True, key=f"prompt_container_{i}"):
                _card_col, _e_col, _d_col = st.columns(
                    [20, 1, 1], gap="small", vertical_alignment="center"
                )
                with _card_col:
                    st.markdown(
                        f'<div class="prompt-card-summary">{summary}{source_badge}</div>'
                        f'<div class="prompt-card-text">{prompt["text"]}</div>',
                        unsafe_allow_html=True,
                    )
                with _e_col:
                    if st.button(":material/edit:", key=f"edit_prompt_{i}", type="secondary"):
                        _edit_prompt_dialog(i, prompt)
                with _d_col:
                    if st.button(":material/delete:", key=f"del_prompt_{i}", type="secondary"):
                        remove_quick_prompt(i)
                        st.rerun()

    # --- Tab 2: General (System Status) ---
    with tab2:
        st.markdown("<div class='section-divider'>MCP Servers</div>", unsafe_allow_html=True)

        servers = mcp_client.connected_servers
        # Show non-Google servers here (Google workspace MCP shown on Google tab)
        rosie_servers = [s for s in servers if s != 'google-workspace']

        if rosie_servers:
            for name in rosie_servers:
                tools = mcp_client._server_tools.get(name, [])
                _render_mcp_card(name, len(tools))
        else:
            st.markdown(
                '<div class="mcp-empty">No MCP servers connected</div>',
                unsafe_allow_html=True
            )

        st.markdown("<div class='section-divider'>Knowledge Base</div>", unsafe_allow_html=True)

        vector_count = vector_store.count()
        st.markdown(
            f'<div class="metric-row">'
            f'<span class="metric-label">Indexed chunks</span>'
            f'<span class="metric-value">{vector_count:,}</span>'
            f'</div>',
            unsafe_allow_html=True
        )

    # --- Tab 3: Jira Integration ---
    with tab3:
        _col_title, _col_badge = st.columns([3, 1])
        with _col_title:
            st.markdown("<div class='section-divider'>Connection</div>", unsafe_allow_html=True)
        with _col_badge:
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

        st.markdown("<div class='section-divider'>Credentials</div>", unsafe_allow_html=True)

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
        if st.button("Save & Test Connection", key="jira_save_test", disabled=not jira_enabled, type="primary"):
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
                st.success(f"Connected as {display_name}")
            except Exception as e:
                st.error(f"Saved, but connection failed: {e}")

    # --- Tab 4: GitHub Integration ---
    with tab4:
        _col_title_gh, _col_badge_gh = st.columns([3, 1])
        with _col_title_gh:
            st.markdown("<div class='section-divider'>Connection</div>", unsafe_allow_html=True)
        with _col_badge_gh:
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

        st.markdown("<div class='section-divider'>Credentials</div>", unsafe_allow_html=True)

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
        if st.button("Save & Test Connection", key="github_save_test", disabled=not github_enabled, type="primary"):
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
                st.success(f"Connected as {result['username']}")
            except Exception as e:
                st.error(f"Saved, but connection failed: {e}")

    # --- Tab 5: Google ---
    with tab5:
        st.markdown("<div class='section-divider'>Account</div>", unsafe_allow_html=True)

        # OAuth status — show user identity
        user_info = st.session_state.get('_user_info', {})
        user_display = user_info.get('email') or user_info.get('name') or user_info.get('given_name', '')
        if user_display:
            photo_url = user_info.get('picture', '')
            photo_html = (
                f'<img src="{photo_url}" width="28" height="28" '
                f'style="border-radius: 50%; border: 2px solid rgba(76, 175, 125, 0.4);">'
            ) if photo_url else ''
            st.markdown(
                f'<div class="oauth-card">'
                f'<span class="mcp-dot active"></span>'
                f'{photo_html}'
                f'<span class="oauth-email">{user_display}</span>'
                f'<span class="mcp-badge active">Authenticated</span>'
                f'</div>',
                unsafe_allow_html=True
            )
        else:
            st.markdown(
                '<div class="oauth-card inactive">'
                '<span class="mcp-dot inactive"></span>'
                '<span class="oauth-label">Google OAuth not connected</span>'
                '</div>',
                unsafe_allow_html=True
            )

        st.markdown("<div class='section-divider'>Workspace MCP</div>", unsafe_allow_html=True)

        # Single google-workspace MCP — provides Gmail, Calendar, Docs
        servers = mcp_client.connected_servers
        gws_connected = 'google-workspace' in servers

        if gws_connected:
            tools = mcp_client._server_tools.get('google-workspace', [])
            _render_mcp_card('google-workspace', len(tools))

            # Show capability chips for the services this MCP provides
            st.markdown(
                '<div class="capability-chips">'
                '<span class="capability-chip">Gmail</span>'
                '<span class="capability-chip">Calendar</span>'
                '<span class="capability-chip">Docs</span>'
                '</div>',
                unsafe_allow_html=True
            )
        else:
            _render_mcp_card_inactive(
                'google-workspace',
                'Requires Google OAuth credentials to activate'
            )

        st.markdown(
            "<p style='font-size: 0.8rem; opacity: 0.4; margin-top: 1rem;'>"
            "Powered by <a href='https://github.com/taylorwilsdon/google_workspace_mcp' "
            "target='_blank' style='color: var(--accent-teal); opacity: 0.7;'>"
            "google_workspace_mcp</a></p>",
            unsafe_allow_html=True
        )
