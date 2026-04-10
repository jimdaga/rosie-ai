# Requirements: Local Agent

**Defined:** 2026-04-08
**Core Value:** Ask a natural language question about your team's work and get an accurate, current answer drawn from emails and meeting notes.

## v3.0 Requirements

Requirements for v3.0 Integrations & Agents milestone. Each maps to roadmap phases.

### Repo Cleanup & Publish

- [ ] **REPO-01**: User can clone and run the project following a README with setup instructions
- [x] **REPO-02**: Repository has .gitignore, LICENSE, and no committed secrets or temp files
- [ ] **REPO-03**: User can build and run the app via Docker (Dockerfile + docker-compose)
- [ ] **REPO-04**: Push to main triggers automated CI (lint + test) via GitHub Actions

### Settings

- [ ] **SETT-01**: User can navigate to a settings section with per-integration config pages (Jira, GitHub, Google)
- [ ] **SETT-02**: User can enable/disable each integration via toggle on its settings page
- [x] **SETT-03**: API tokens are stored encrypted in SQLite (Fernet), never in plaintext
- [x] **SETT-04**: User can click "Test Connection" on any integration page and see success/failure feedback
- [x] **SETT-05**: User can customize Rosie's chat personality via a settings field (tone, style injected into system prompt)

### Jira Integration

- [ ] **JIRA-01**: User can configure Jira Cloud credentials (email + API token) and board/project filter on the Jira settings page
- [ ] **JIRA-02**: Active sprint issues assigned to the user sync to the tasks page with Jira icons (distinct from local tasks)
- [ ] **JIRA-03**: User can ask "What's in the current sprint?" in chat and get an AI-generated summary
- [ ] **JIRA-04**: User can ask "Show me emails about PROJ-123" and get cross-context results linking emails to Jira issues
- [ ] **JIRA-05**: Scheduled agent alerts user when sprint is ending with open issues remaining

### GitHub Integration

- [ ] **GH-01**: User can configure GitHub PAT and a list of repos to monitor on the GitHub settings page
- [ ] **GH-02**: Open PRs (user's + peers') for configured repos appear on a GitHub activity view with status indicators
- [ ] **GH-03**: AI-generated summaries are created for each new PR discovered during sync
- [ ] **GH-04**: User can ask "Show me emails about PR #42" and get cross-context results linking emails to GitHub PRs
- [ ] **GH-05**: Scheduled agent notifies user of PRs awaiting their review

### AI Agents

- [ ] **AGNT-01**: User can view agent-generated notifications in a notification center (new UI component)
- [ ] **AGNT-02**: User can configure agent schedules (e.g., daily at 8am) with a manual "Run Now" button
- [ ] **AGNT-03**: Daily summary agent produces a multi-source digest (emails, tasks, calendar, Jira, GitHub) at scheduled time
- [ ] **AGNT-04**: User can write a custom freeform prompt, assign it a schedule, and the agent executes it at the specified time
- [ ] **AGNT-05**: Agent execution has hard limits (max turns, token budget, timeout) to prevent runaway loops

## Future Requirements

Deferred to v4.0+.

### Jira Enhancements

- **JIRA-F01**: Sprint burndown chart in chat ("How's our sprint tracking?")
- **JIRA-F02**: Multi-board support (multiple Jira boards simultaneously)
- **JIRA-F03**: Bi-directional sync (update Jira issues from local app)

### GitHub Enhancements

- **GH-F01**: Commit message search across repos via RAG
- **GH-F02**: Inline PR commenting from local app
- **GH-F03**: GitHub webhooks for real-time updates (requires public endpoint)

### AI Agent Enhancements

- **AGNT-F01**: Agent-to-agent communication (chaining)
- **AGNT-F02**: Context-aware summaries based on chat history topics
- **AGNT-F03**: 24/7 background service (systemd/launchd)

### Settings Enhancements

- **SETT-F01**: Multi-account support per integration
- **SETT-F02**: Settings sync across devices
- **SETT-F03**: Token expiry warnings

## Out of Scope

| Feature | Reason |
|---------|--------|
| Bi-directional Jira sync | Conflict resolution complexity, field mapping fragility — use Jira web UI for updates |
| Full code browsing in local UI | Duplicates GitHub UI, syntax highlighting complexity |
| Inline PR commenting | GitHub's review UI is superior, comment threading complexity |
| Real-time webhooks (Jira/GitHub) | Requires public endpoint, incompatible with local-first architecture — polling sufficient |
| OAuth for Jira/GitHub | User has no admin access, PAT/API token auth simpler for single-user |
| Custom Jira field syncing | Per-org custom fields are brittle, sync core fields only |
| Slack integration | Deferred, may have corporate access limitations |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| REPO-01 | Phase 14 | Pending |
| REPO-02 | Phase 10 | Complete |
| REPO-03 | Phase 14 | Pending |
| REPO-04 | Phase 14 | Pending |
| SETT-01 | Phase 10 | Pending |
| SETT-02 | Phase 10 | Pending |
| SETT-03 | Phase 10 | Complete |
| SETT-04 | Phase 10 | Complete |
| SETT-05 | Phase 10 | Complete |
| JIRA-01 | Phase 11 | Pending |
| JIRA-02 | Phase 11 | Pending |
| JIRA-03 | Phase 11 | Pending |
| JIRA-04 | Phase 11 | Pending |
| JIRA-05 | Phase 13 | Pending |
| GH-01 | Phase 12 | Pending |
| GH-02 | Phase 12 | Pending |
| GH-03 | Phase 12 | Pending |
| GH-04 | Phase 12 | Pending |
| GH-05 | Phase 13 | Pending |
| AGNT-01 | Phase 13 | Pending |
| AGNT-02 | Phase 13 | Pending |
| AGNT-03 | Phase 13 | Pending |
| AGNT-04 | Phase 13 | Pending |
| AGNT-05 | Phase 13 | Pending |

**Coverage:**
- v3.0 requirements: 24 total
- Mapped to phases: 24 (100%)
- Unmapped: 0 ✓

---
*Requirements defined: 2026-04-08*
*Last updated: 2026-04-08 after v3.0 roadmap creation*
