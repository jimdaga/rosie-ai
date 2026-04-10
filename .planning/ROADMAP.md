# Roadmap: Local Agent

## Milestones

- ✅ **v1.0 MVP** - Phases 1-4 (shipped 2026-04-06)
- ✅ **v2.0 Agentic UI** - Phases 5-9 (shipped 2026-04-08)
- 🚧 **v3.0 Integrations & Agents** - Phases 10-14 (in progress)

## Phases

<details>
<summary>✅ v1.0 MVP (Phases 1-4) - SHIPPED 2026-04-06</summary>

- [x] Phase 1: Foundation & Data Access (2/2 plans) - completed 2026-04-06
- [x] Phase 2: Knowledge Base & RAG (3/3 plans) - completed 2026-04-06
- [x] Phase 3: Query Interfaces (3/3 plans) - completed 2026-04-06
- [x] Phase 4: Production Ready (2/2 plans) - completed 2026-04-06

</details>

<details>
<summary>✅ v2.0 Agentic UI (Phases 5-9) - SHIPPED 2026-04-08</summary>

- [x] Phase 5: Multi-Page Foundation + Tile Homepage (2/2 plans) - completed 2026-04-07
- [x] Phase 6: Enhanced Task Management (4/4 plans) - completed 2026-04-07
- [x] Phase 7: Calendar Integration (4/4 plans) - completed 2026-04-07
- [x] Phase 8: Agentic Behavior (3/3 plans) - completed 2026-04-08
- [x] Phase 9: Visual Polish (2/2 plans) - completed 2026-04-08

</details>

### 🚧 v3.0 Integrations & Agents (In Progress)

**Milestone Goal:** Connect external developer tools (Jira, GitHub) and add autonomous scheduled agents to evolve from a personal email/calendar assistant into a full developer productivity hub.

- [ ] **Phase 10: Settings & Foundation** - Encrypted credential storage, per-integration config pages, user preferences
- [ ] **Phase 11: Jira Integration** - Sprint sync, API token auth, AI summaries, cross-context linking
- [ ] **Phase 12: GitHub Integration** - Repository monitoring, PR tracking, AI summaries, activity feed
- [ ] **Phase 13: AI Scheduled Agents** - Server-side scheduling, notification center, proactive alerts, daily summaries
- [ ] **Phase 14: Repository Publishing** - README, Docker, CI/CD, open source preparation

## Phase Details

### Phase 10: Settings & Foundation
**Goal**: User can securely configure all integrations with encrypted credential storage and per-integration settings pages
**Depends on**: Phase 9
**Requirements**: SETT-01, SETT-02, SETT-03, SETT-04, SETT-05, REPO-02
**Success Criteria** (what must be TRUE):
  1. User can navigate to a settings section with separate config pages for Jira, GitHub, and General preferences
  2. User can store API tokens for Jira and GitHub, which are encrypted in SQLite and never visible in plaintext
  3. User can enable/disable any integration via toggle and see immediate effect on sync daemons
  4. User can click "Test Connection" on any integration page and see success/failure feedback within seconds
  5. User can customize Rosie's chat personality and see the new tone in subsequent chat responses
  6. Repository has no committed secrets, temp files, or sensitive data (cleaned .gitignore)
**Plans:** 1/3 plans executed

Plans:
- [ ] 10-01-PLAN.md — Backend foundation: encryption, DB v5 migration, config extensions, connection testers
- [ ] 10-02-PLAN.md — Settings UI: 5-tab rewrite with forms, save+test, personality injection
- [ ] 10-03-PLAN.md — Repo cleanup: delete temp files, expand .gitignore

### Phase 11: Jira Integration
**Goal**: User can track active sprint work from Jira Cloud alongside local tasks with AI-powered sprint summaries
**Depends on**: Phase 10
**Requirements**: JIRA-01, JIRA-02, JIRA-03, JIRA-04
**Success Criteria** (what must be TRUE):
  1. User can configure Jira Cloud credentials (email + API token) and board/project filter on the Jira settings page
  2. User sees active sprint issues assigned to them appear on the tasks page with Jira icons (distinct from local tasks)
  3. User can ask "What's in the current sprint?" in chat and get an AI-generated summary of sprint scope and status
  4. User can ask "Show me emails about PROJ-123" and get results linking emails to Jira issues by ticket key
**Plans**: TBD

Plans:
- [ ] 11-01: TBD
- [ ] 11-02: TBD

### Phase 12: GitHub Integration
**Goal**: User can monitor open PRs across configured repos with AI-generated summaries and email cross-context linking
**Depends on**: Phase 10
**Requirements**: GH-01, GH-02, GH-03, GH-04
**Success Criteria** (what must be TRUE):
  1. User can configure GitHub PAT and a list of repos to monitor on the GitHub settings page
  2. User sees open PRs (theirs and peers') for configured repos on a GitHub activity view with status indicators
  3. User can view AI-generated summaries for each PR that explain intent and key changes
  4. User can ask "Show me emails about PR #42" and get results linking emails to GitHub PRs
**Plans**: TBD

Plans:
- [ ] 12-01: TBD
- [ ] 12-02: TBD

### Phase 13: AI Scheduled Agents
**Goal**: Autonomous agents run on schedules to produce proactive notifications and multi-source daily summaries
**Depends on**: Phase 11, Phase 12
**Requirements**: AGNT-01, AGNT-02, AGNT-03, AGNT-04, AGNT-05, JIRA-05, GH-05
**Success Criteria** (what must be TRUE):
  1. User can view agent-generated notifications in a notification center (new UI component showing unread count)
  2. User can configure agent schedules (e.g., daily at 8am) and manually trigger "Run Now" for testing
  3. User receives a daily summary digest at scheduled time covering emails, tasks, calendar, Jira sprint, and GitHub PRs
  4. User can write a custom freeform prompt, assign it a schedule, and see it execute at the specified time
  5. User is protected from runaway agents by hard limits (max turns, token budget, timeout) with clear error messages
  6. User is alerted when sprint is ending with open issues remaining (Jira scheduled agent)
  7. User is notified of PRs awaiting their review (GitHub scheduled agent)
**Plans**: TBD

Plans:
- [ ] 13-01: TBD
- [ ] 13-02: TBD

### Phase 14: Repository Publishing
**Goal**: Project is GitHub-ready with comprehensive documentation, containerization, and automated CI
**Depends on**: Phase 13
**Requirements**: REPO-01, REPO-03, REPO-04
**Success Criteria** (what must be TRUE):
  1. User can clone the repository and successfully run the project by following README setup instructions
  2. User can build and run the app via Docker using provided Dockerfile and docker-compose.yml
  3. Push to main triggers automated CI (lint + test) via GitHub Actions with visible pass/fail status
  4. Repository has LICENSE file (MIT), CONTRIBUTING.md, and security-reviewed .gitignore
**Plans**: TBD

Plans:
- [ ] 14-01: TBD

## Progress

**Execution Order:**
Phases execute in numeric order: 10 → 11 → 12 → 13 → 14

| Phase | Milestone | Plans Complete | Status | Completed |
|-------|-----------|----------------|--------|-----------|
| 1. Foundation & Data Access | v1.0 | 2/2 | Complete | 2026-04-06 |
| 2. Knowledge Base & RAG | v1.0 | 3/3 | Complete | 2026-04-06 |
| 3. Query Interfaces | v1.0 | 3/3 | Complete | 2026-04-06 |
| 4. Production Ready | v1.0 | 2/2 | Complete | 2026-04-06 |
| 5. Multi-Page Foundation | v2.0 | 2/2 | Complete | 2026-04-07 |
| 6. Enhanced Task Management | v2.0 | 4/4 | Complete | 2026-04-07 |
| 7. Calendar Integration | v2.0 | 4/4 | Complete | 2026-04-07 |
| 8. Agentic Behavior | v2.0 | 3/3 | Complete | 2026-04-08 |
| 9. Visual Polish | v2.0 | 2/2 | Complete | 2026-04-08 |
| 10. Settings & Foundation | 1/3 | In Progress|  | - |
| 11. Jira Integration | v3.0 | 0/2 | Not started | - |
| 12. GitHub Integration | v3.0 | 0/2 | Not started | - |
| 13. AI Scheduled Agents | v3.0 | 0/2 | Not started | - |
| 14. Repository Publishing | v3.0 | 0/1 | Not started | - |

## Coverage Summary

**v1.0 Requirements:** 17 mapped (100%) - archived to milestones/v1.0-REQUIREMENTS.md
**v2.0 Requirements:** 15 mapped (100%) - archived to milestones/v2.0-REQUIREMENTS.md
**v3.0 Requirements:** 24 mapped (100%) - see REQUIREMENTS.md

---
*Last updated: 2026-04-10 after Phase 10 planning*
