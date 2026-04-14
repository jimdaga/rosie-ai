"""Centralized theme module for Rosie UI.

Provides a single source of truth for all visual styling:
- CSS variables for colors, spacing, typography, and transitions
- Google Fonts Work Sans typography
- Component styles (cards, buttons, tabs, inputs)
- Loading states (skeleton loaders with shimmer animation)
- Error and empty state styles
- Brand elements (logo, mascot)
- Page-specific styles from chat, tasks, calendar, home pages
"""


def get_theme_css() -> str:
    """Return complete theme CSS as a single <style> block.

    Returns:
        str: Complete CSS string wrapped in <style> tags, ready for st.markdown().
    """
    return """
<style>
/* ========== Section 1: Google Fonts Import ========== */
@import url('https://fonts.googleapis.com/css2?family=Work+Sans:wght@400;600&display=swap');

/* ========== Section 2: CSS Variables (Light Theme Defaults) ========== */
:root {
    /* Colors - Light theme */
    --primary-blue: #3B6BA5;
    --accent-teal: #5BA4B5;
    --success-green: #4CAF7D;
    --error-red: #F44336;
    --bg-primary: #F4F6F9;
    --bg-secondary: #FFFFFF;
    --text-primary: #1A1A1A;
    --text-secondary: #666666;

    /* Spacing (8-point scale) */
    --gap-xs: 4px;
    --gap-sm: 8px;
    --gap-md: 16px;
    --gap-lg: 24px;
    --gap-xl: 32px;
    --gap-2xl: 48px;
    --gap-3xl: 64px;
    --page-padding: 1.5rem;
    --card-padding: 1rem;
    --element-gap: 0.5rem;

    /* Typography */
    --text-body: 16px;
    --text-label: 14px;
    --text-heading: 20px;
    --text-display: 28px;
    --line-height: 1.5;

    /* Transitions */
    --transition-quick: 150ms cubic-bezier(0.4, 0, 0.2, 1);
    --transition-smooth: 200ms cubic-bezier(0.4, 0, 0.2, 1);
}

/* ========== Section 3: Dark Theme Overrides ========== */
@media (prefers-color-scheme: dark) {
    :root {
        --primary-blue: #5BA4B5;
        --accent-teal: #3B6BA5;
        --bg-primary: #151921;
        --bg-secondary: #1E222A;
        --text-primary: #E8E8E8;
        --text-secondary: #A0A0A0;
    }
}

/* ========== Section 4: Global Typography ========== */
body, h1, h2, h3, h4, h5, h6 {
    font-family: 'Work Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    line-height: var(--line-height);
}

/* ========== Section 5: Sidebar Layout (from app.py) ========== */
/* Hide empty sidebar header */
[data-testid="stSidebarHeader"] {
    display: none;
}

/* Reduce whitespace above main content */
.stMainBlockContainer {
    max-width: 100% !important;
    padding-top: 1rem !important;
    padding-left: var(--page-padding);
    padding-right: var(--page-padding);
}
[data-testid="stHeader"] {
    height: 2.5rem;
}

/* Sidebar: logo divider + Settings pinned to bottom */
[data-testid="stSidebarHeader"] {
    border-bottom: 1px solid rgba(49, 51, 63, 0.15);
    padding-bottom: 0.75rem;
}
[data-testid="stSidebarContent"] {
    display: flex;
    flex-direction: column;
    height: 100vh;
    overflow: hidden;
}
[data-testid="stSidebarNav"] {
    flex: 1;
    display: flex;
    flex-direction: column;
    min-height: 0;
    padding-top: 4rem;
}
[data-testid="stSidebarNavItems"] {
    flex: 1;
    display: flex;
    flex-direction: column;
}
/* Hide all section headers/separators in sidebar nav */
[data-testid="stSidebarNavItems"] > div > header {
    display: none;
}
/* Make nav separator match the greeting border style */
[data-testid="stSidebarNavSeparator"] {
    border-bottom: 1px solid rgba(128, 128, 128, 0.25) !important;
    margin: 0 !important;
    padding: 0.5rem 0 0 !important;
}

/* Push Settings section to bottom */
[data-testid="stSidebarNavItems"] > div:last-child {
    margin-top: auto;
    padding-top: 0.5rem;
    padding-bottom: 0;
}
/* User content split: greeting goes to top, logo stays at bottom */
[data-testid="stSidebarUserContent"] {
    flex-shrink: 0;
    padding: 0 1rem 0.25rem;
    border-top: none !important;
}

/* Move greeting to top of sidebar via fixed position */
.user-greeting {
    display: flex;
    align-items: center;
    gap: 0.6rem;
    padding: 0.75rem 0;
    font-size: 0.9rem;
    position: fixed;
    top: 0;
    left: 0;
    width: var(--sidebar-width, 245px);
    padding-left: 1.25rem;
    z-index: 10;
    background: var(--background-color);
    border-bottom: 1px solid rgba(128, 128, 128, 0.25);
}

/* Tighter card padding */
[data-testid="stVerticalBlock"] > div[data-testid="stVerticalBlockBorderWrapper"] > div > div {
    padding-top: 0.5rem;
    padding-bottom: 0.5rem;
}

/* Suggestion chip buttons: smaller, rounded pill style (theme-aware) */
button[data-testid="stBaseButton-secondary"][kind="secondary"] {
    font-size: 0.78rem;
    padding: 0.3rem 0.5rem;
    border-radius: 1rem;
    border: 1px solid var(--secondary-background-color);
    color: var(--text-color);
    background: var(--secondary-background-color);
    line-height: 1.3;
    opacity: 0.8;
}
button[data-testid="stBaseButton-secondary"][kind="secondary"]:hover {
    opacity: 1;
    border-color: var(--text-color);
}

/* ========== Section 6: Component Styles ========== */
/* Card/Tile component — ROSA-inspired dense cards */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--bg-secondary);
    border: 1px solid rgba(128, 128, 128, 0.12);
    border-radius: 10px;
    box-shadow: none;
    padding: var(--card-padding);
    transition: all var(--transition-smooth);
}

div[data-testid="stVerticalBlockBorderWrapper"]:hover {
    border-color: rgba(128, 128, 128, 0.25);
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
}

/* Section divider — thin rule with label (ROSA-style) */
.section-divider {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    margin: 1.5rem 0 1rem;
    font-size: 0.85rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    opacity: 0.6;
}
.section-divider::after {
    content: '';
    flex: 1;
    height: 1px;
    background: rgba(128, 128, 128, 0.25);
}

/* Warning banner — ROSA-style alert */
.warning-banner {
    background: rgba(251, 188, 4, 0.08);
    border: 1px solid rgba(251, 188, 4, 0.25);
    border-left: 3px solid #fbbc04;
    border-radius: 6px;
    padding: 0.6rem 1rem;
    font-size: 0.85rem;
    margin-bottom: 1rem;
}

/* Metric row — label left, value right (ROSA card style) */
.metric-row {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    padding: 0.3rem 0;
    border-bottom: 1px solid rgba(128, 128, 128, 0.08);
    font-size: 0.9rem;
}
.metric-row:last-child { border-bottom: none; }
.metric-row .metric-label { opacity: 0.6; }
.metric-row .metric-value { font-weight: 600; }

/* Input focus states */
input[type="text"]:focus,
input[type="email"]:focus,
textarea:focus {
    border-color: var(--primary-blue) !important;
    transition: border-color var(--transition-quick);
}

/* Tab active states */
button[data-testid="stBaseButton-header"] {
    transition: all var(--transition-quick);
}

/* Popover dialogs — wider than default button width */
[data-testid="stPopover"] > div {
    min-width: 320px !important;
}

/* Button hover states */
button:hover {
    opacity: 0.9;
    transition: opacity var(--transition-quick);
}

/* ========== Section 7: Page-Specific Styles ========== */
/* Chat page: iMessage-style bubbles with tails */

/* Bubble color variables */
:root {
    --bubble-user: var(--primary-blue);
    --bubble-assistant: #1F2733;
}

/* Strip default chat message chrome */
div[data-testid="stChatMessage"] {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    gap: 0.5rem !important;
    padding: 0.15rem 0 !important;
    overflow: visible !important;
}

/* Avatar: pin to bottom of bubble */
div[data-testid="stChatMessage"] > :first-child {
    align-self: flex-end !important;
    background: transparent !important;
}

/* Assistant avatar: match user avatar size */
div[data-testid="stChatMessage"]:has(div[aria-label="Chat message from assistant"]) > :first-child {
    font-size: 1.75rem !important;
    width: 2.25rem !important;
    height: 2.25rem !important;
}

/* User avatar: nudge down to align with tail curve (IMG element, not div) */
div[data-testid="stChatMessage"]:has(div[aria-label="Chat message from user"]) > :first-child {
    transform: translateY(4px) !important;
}

/* --- User messages: blue bubble, right-aligned with tail --- */
div[data-testid="stChatMessage"]:has(div[aria-label="Chat message from user"]) {
    flex-direction: row-reverse !important;
}

div[data-testid="stChatMessage"]:has(div[aria-label="Chat message from user"]) > div:last-child {
    background: var(--bubble-user) !important;
    border-radius: 18px 18px 0 18px !important;
    padding: 0.6rem 1rem !important;
    max-width: 75% !important;
    margin-left: auto !important;
    margin-right: 8px !important;
    position: relative !important;
    overflow: visible !important;
}

/* User tail: bubble-colored extension */
div[data-testid="stChatMessage"]:has(div[aria-label="Chat message from user"]) > div:last-child::before {
    content: '' !important;
    position: absolute !important;
    bottom: 0 !important;
    right: -8px !important;
    width: 20px !important;
    height: 20px !important;
    background: var(--bubble-user) !important;
    border-bottom-left-radius: 16px !important;
}

/* User tail: background mask that carves the curve */
div[data-testid="stChatMessage"]:has(div[aria-label="Chat message from user"]) > div:last-child::after {
    content: '' !important;
    position: absolute !important;
    bottom: 0 !important;
    right: -16px !important;
    width: 16px !important;
    height: 20px !important;
    background: var(--background-color, #151921) !important;
    border-bottom-left-radius: 12px !important;
}

div[data-testid="stChatMessage"]:has(div[aria-label="Chat message from user"]) > div:last-child p,
div[data-testid="stChatMessage"]:has(div[aria-label="Chat message from user"]) > div:last-child li,
div[data-testid="stChatMessage"]:has(div[aria-label="Chat message from user"]) > div:last-child span,
div[data-testid="stChatMessage"]:has(div[aria-label="Chat message from user"]) > div:last-child a {
    color: #ffffff !important;
}

/* --- Assistant messages: dark bubble, left-aligned with tail --- */
div[data-testid="stChatMessage"]:has(div[aria-label="Chat message from assistant"]) > div:last-child {
    background: var(--bubble-assistant) !important;
    border-radius: 18px 18px 18px 0 !important;
    padding: 0.6rem 1rem !important;
    max-width: 85% !important;
    margin-left: 8px !important;
    position: relative !important;
    overflow: visible !important;
}

/* Assistant tail: bubble-colored extension */
div[data-testid="stChatMessage"]:has(div[aria-label="Chat message from assistant"]) > div:last-child::before {
    content: '' !important;
    position: absolute !important;
    bottom: 0 !important;
    left: -8px !important;
    width: 20px !important;
    height: 20px !important;
    background: var(--bubble-assistant) !important;
    border-bottom-right-radius: 16px !important;
}

/* Assistant tail: background mask that carves the curve */
div[data-testid="stChatMessage"]:has(div[aria-label="Chat message from assistant"]) > div:last-child::after {
    content: '' !important;
    position: absolute !important;
    bottom: 0 !important;
    left: -16px !important;
    width: 16px !important;
    height: 20px !important;
    background: var(--background-color, #151921) !important;
    border-bottom-right-radius: 12px !important;
}

/* Code blocks inside assistant bubbles — slightly darker inset */
div[data-testid="stChatMessage"]:has(div[aria-label="Chat message from assistant"]) pre {
    background: rgba(0, 0, 0, 0.2) !important;
    border-radius: 8px !important;
}

/* Meeting context pill floats above user bubble */
div[data-testid="stChatMessage"]:has(div[aria-label="Chat message from user"]) .meeting-pill {
    margin-bottom: 0.4rem;
}

/* Tasks page: Compact task list styling */
/* Tighten spacing between task rows */
div[data-testid="stVerticalBlock"] > div[data-testid="stVerticalBlockBorderWrapper"] {
    margin-bottom: 0px;
}
div[data-testid="stVerticalBlock"] > div:has(> div > button[kind]) {
    margin-bottom: -8px;
}
/* Task detail column visual separator — scoped via marker class */
div[data-testid="stColumn"]:has(.task-detail-marker) {
    border-left: 2px solid rgba(128, 128, 128, 0.25) !important;
    padding-left: 1.5rem !important;
}
/* Left-align task buttons and remove border for clean row look */
div[data-testid="stColumn"]:first-child div[role="tabpanel"] button[data-testid^="stBaseButton"] {
    display: flex !important;
    justify-content: flex-start !important;
    text-align: left !important;
    padding-left: 0.75rem !important;
    border: none !important;
    background: transparent !important;
    border-radius: 0.5rem !important;
}
div[data-testid="stColumn"]:first-child div[role="tabpanel"] button[data-testid^="stBaseButton"] > div {
    justify-content: flex-start !important;
}
div[data-testid="stColumn"]:first-child div[role="tabpanel"] button[data-testid^="stBaseButton"]:hover {
    background: rgba(128, 128, 128, 0.15) !important;
}
div[data-testid="stColumn"]:first-child div[role="tabpanel"] button[data-testid="stBaseButton-primary"] {
    background: rgba(128, 128, 128, 0.2) !important;
}

/* Calendar page: Weekly grid layout */
.calendar-grid {
    display: grid;
    grid-template-columns: 60px repeat(5, 1fr);
    gap: 1px;
    background-color: rgba(128, 128, 128, 0.3);
    border: 1px solid rgba(128, 128, 128, 0.3);
    border-radius: 4px;
    overflow: hidden;
}
.time-slot {
    background: var(--background-color, #1a1a2e);
    padding: 8px 4px;
    font-size: 0.8em;
    color: rgba(128, 128, 128, 0.8);
    text-align: right;
    min-height: 60px;
    border-right: 2px solid rgba(128, 128, 128, 0.3);
}
.day-header {
    background: var(--primary-blue);
    color: white;
    padding: 12px 8px;
    font-weight: bold;
    text-align: center;
    font-size: 0.9em;
}
.day-header.today {
    background: var(--accent-teal);
    border-bottom: 3px solid #fbbc04;
}
.event-cell {
    background: var(--background-color, #1a1a2e);
    padding: 2px;
    min-height: 60px;
    position: relative;
    vertical-align: top;
}
.event-block {
    background: rgba(59, 107, 165, 0.15);
    border-left: 3px solid var(--primary-blue);
    padding: 4px 6px;
    margin: 2px;
    font-size: 0.82em;
    border-radius: 2px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}
.event-block a {
    color: var(--accent-teal);
    text-decoration: none;
}
.event-block a:hover {
    text-decoration: underline;
}
.event-block small {
    color: rgba(128, 128, 128, 0.8);
    font-size: 0.85em;
}
.corner-cell {
    background: var(--background-color, #1a1a2e);
    border-right: 2px solid rgba(128, 128, 128, 0.3);
}
@media (max-width: 768px) {
    .calendar-grid {
        grid-template-columns: 50px repeat(5, 1fr);
    }
    .event-block { font-size: 0.75em; padding: 2px 4px; }
    .day-header { padding: 8px 4px; font-size: 0.8em; }
}

/* Home page: Task buttons left-aligned, past event styling */
[data-testid='stLayoutWrapper'] > [data-testid='stVerticalBlock'] > [data-testid='stElementContainer'] [data-testid='stButton'] button[kind='tertiary'],
[data-testid='stLayoutWrapper'] > [data-testid='stVerticalBlock'] > [data-testid='stElementContainer'] [data-testid='stButton'] button[kind='tertiary'] > div {
    text-align: left;
    justify-content: flex-start;
}
[data-testid='stColumn']:last-child > [data-testid='stVerticalBlock'] > [data-testid='stElementContainer'] {
    align-self: flex-end;
}
.past-event {
    opacity: 0.35;
}
.past-event a {
    color: rgba(128, 128, 128, 0.8) !important;
}

/* Meeting summary context pill (chat page) */
.meeting-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    background: rgba(59, 107, 165, 0.15);
    border: 1px solid rgba(59, 107, 165, 0.3);
    border-radius: 999px;
    padding: 0.35rem 0.85rem;
    font-size: 0.8rem;
    color: var(--accent-teal);
    margin-bottom: 0.25rem;
}
.meeting-pill .pill-icon { font-size: 0.9rem; }
.meeting-pill .pill-time { opacity: 0.7; }
.meeting-pill .pill-title { font-weight: 500; }

/* ========== Section 7b: Chat History Sidebar ========== */
/* Chat page sidebar: remove top clipping from first column */
[data-testid="stHorizontalBlock"]:first-of-type > [data-testid="stColumn"]:first-child {
    overflow: visible;
    padding-top: 0;
}

/* Chat sidebar conversation buttons: subtle, text-like appearance */
[data-testid="stColumn"]:first-child button[data-testid="stBaseButton-tertiary"][key^="conv_"],
[data-testid="stColumn"]:first-child button[kind="tertiary"][key^="conv_"] {
    font-size: 0.82rem;
    text-align: left;
    justify-content: flex-start;
    padding: 0.4rem 0.6rem;
    border-radius: 6px;
    border: none;
    background: transparent;
    opacity: 0.7;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
[data-testid="stColumn"]:first-child button[data-testid="stBaseButton-tertiary"][key^="conv_"]:hover,
[data-testid="stColumn"]:first-child button[kind="tertiary"][key^="conv_"]:hover {
    background: rgba(128, 128, 128, 0.12);
    opacity: 1;
}
/* Active conversation: subtle highlight instead of button look */
[data-testid="stColumn"]:first-child button[data-testid="stBaseButton-tertiary"][key^="conv_"].active-conv {
    background: rgba(59, 107, 165, 0.18);
    opacity: 1;
    font-weight: 500;
}

/* ========== Section 8: Skeleton Loaders ========== */
.skeleton {
    background: linear-gradient(90deg, rgba(200, 200, 200, 0.15) 0%, rgba(200, 200, 200, 0.25) 50%, rgba(200, 200, 200, 0.15) 100%);
    background-size: 200% 100%;
    animation: shimmer 1.5s ease-in-out infinite;
    border-radius: 4px;
}

@keyframes shimmer {
    0% { background-position: 200% 0; }
    100% { background-position: -200% 0; }
}

.skeleton-tile {
    height: 120px;
    margin-bottom: 1rem;
}

.skeleton-task {
    height: 40px;
    margin-bottom: 0.5rem;
}

.skeleton-calendar-grid {
    display: grid;
    grid-template-columns: repeat(7, 1fr);
    gap: 0.5rem;
}

.skeleton-calendar-cell {
    height: 60px;
}

.skeleton-chat {
    width: 60%;
    height: 60px;
    margin-bottom: 1rem;
}

/* ========== Section 9: Error/Empty States ========== */
.error-banner {
    background: rgba(244, 67, 54, 0.1);
    border-left: 4px solid var(--error-red);
    padding: 1rem 1.25rem;
    margin: 1rem 0;
    border-radius: 4px;
    color: var(--text-primary);
}

.error-banner strong {
    color: #d32f2f;
    font-weight: 600;
}

.empty-state {
    text-align: center;
    padding: 2rem 1rem;
    color: rgba(128, 128, 128, 0.7);
}

/* ========== Section 10: Brand Elements ========== */
.brand-logo {
    padding: 0.25rem 0 1rem;
    transition: opacity var(--transition-quick);
}
.brand-logo img {
    height: 64px;
    width: auto;
    mix-blend-mode: screen;
}
.brand-logo:hover {
    opacity: 0.8;
}

.rosie-mascot {
    position: fixed;
    bottom: 0.5rem;
    right: 0.5rem;
    z-index: 1;
    opacity: 0.75;
    pointer-events: none;
    transition: opacity var(--transition-smooth), transform var(--transition-smooth);
}

.rosie-mascot:hover {
    opacity: 1;
    transform: scale(1.05);
    pointer-events: auto;
}

/* ========== Section 11: Settings Page ========== */
/* Tab bar — clear navigation with active indicator */
[data-baseweb="tab-list"] {
    gap: 0 !important;
    border-bottom: 1px solid rgba(128, 128, 128, 0.15) !important;
    background: transparent !important;
}

[data-baseweb="tab"] {
    font-size: 0.85rem !important;
    font-weight: 500 !important;
    letter-spacing: 0.02em;
    padding: 0.75rem 1.5rem !important;
    color: rgba(232, 232, 232, 0.4) !important;
    border-bottom: 2px solid transparent !important;
    margin-bottom: -1px !important;
    transition: all 150ms ease !important;
    background: transparent !important;
}

[data-baseweb="tab"]:hover {
    color: rgba(232, 232, 232, 0.75) !important;
    background: rgba(128, 128, 128, 0.06) !important;
}

[data-baseweb="tab"][aria-selected="true"] {
    color: var(--accent-teal) !important;
    border-bottom-color: var(--accent-teal) !important;
    font-weight: 600 !important;
}

/* Hide default Streamlit tab highlight bar */
[data-baseweb="tab-highlight"] {
    display: none !important;
}

/* MCP Server Cards */
.mcp-server-card {
    background: rgba(128, 128, 128, 0.05);
    border: 1px solid rgba(128, 128, 128, 0.12);
    border-radius: 8px;
    padding: 0.75rem 1rem;
    margin-bottom: 0.5rem;
    transition: border-color var(--transition-smooth);
}

.mcp-server-card:hover {
    border-color: rgba(128, 128, 128, 0.25);
}

.mcp-server-card.inactive {
    opacity: 0.6;
}

.mcp-server-header {
    display: flex;
    align-items: center;
    gap: 0.6rem;
}

.mcp-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    flex-shrink: 0;
}

.mcp-dot.active {
    background: var(--success-green);
    box-shadow: 0 0 6px rgba(76, 175, 125, 0.4);
}

.mcp-dot.inactive {
    background: rgba(128, 128, 128, 0.35);
}

.mcp-name {
    font-weight: 600;
    font-size: 0.9rem;
    flex: 1;
}

.mcp-badge {
    font-size: 0.72rem;
    padding: 0.15rem 0.6rem;
    border-radius: 999px;
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.03em;
}

.mcp-badge.active {
    background: rgba(76, 175, 125, 0.12);
    color: var(--success-green);
    border: 1px solid rgba(76, 175, 125, 0.3);
}

.mcp-badge.inactive {
    background: rgba(128, 128, 128, 0.1);
    color: rgba(128, 128, 128, 0.6);
    border: 1px solid rgba(128, 128, 128, 0.2);
}

.mcp-server-detail {
    font-size: 0.8rem;
    opacity: 0.45;
    margin-top: 0.3rem;
    padding-left: 1.15rem;
}

.mcp-empty {
    text-align: center;
    padding: 1.5rem;
    color: rgba(128, 128, 128, 0.45);
    font-size: 0.85rem;
}

/* Google Workspace capability chips */
.capability-chips {
    display: flex;
    gap: 0.5rem;
    margin-top: 0.5rem;
    padding-left: 1.15rem;
    flex-wrap: wrap;
}

.capability-chip {
    font-size: 0.72rem;
    padding: 0.2rem 0.65rem;
    border-radius: 999px;
    background: rgba(59, 107, 165, 0.1);
    color: var(--accent-teal);
    border: 1px solid rgba(59, 107, 165, 0.2);
    font-weight: 500;
    letter-spacing: 0.02em;
}

/* OAuth card */
.oauth-card {
    background: rgba(76, 175, 125, 0.06);
    border: 1px solid rgba(76, 175, 125, 0.15);
    border-radius: 8px;
    padding: 0.75rem 1rem;
    display: flex;
    align-items: center;
    gap: 0.6rem;
}

.oauth-card.inactive {
    background: rgba(128, 128, 128, 0.05);
    border-color: rgba(128, 128, 128, 0.12);
}

.oauth-label {
    font-size: 0.85rem;
    opacity: 0.5;
}

.oauth-email {
    font-weight: 600;
    font-size: 0.9rem;
    flex: 1;
}

/* Quick Prompt Cards (Settings page) */
.prompt-card-summary {
    font-weight: 600;
    font-size: 0.9rem;
    display: flex;
    align-items: center;
}

.prompt-card-text {
    font-size: 0.8rem;
    opacity: 0.5;
    margin-top: 0.3rem;
    margin-bottom: 0.5rem;
    line-height: 1.4;
}

/* Prompt card action buttons — blue outlined icon buttons inside card */
div[data-testid="stVerticalBlockBorderWrapper"]:has(.prompt-card-summary) button[kind="secondary"] {
    border: 1px solid rgba(59, 107, 165, 0.45) !important;
    border-radius: 6px !important;
    color: var(--primary-blue) !important;
    background: rgba(59, 107, 165, 0.08) !important;
    padding: 0.35rem 0.5rem !important;
    font-size: 0.85rem !important;
    min-height: unset !important;
    transition: all var(--transition-quick) !important;
}
div[data-testid="stVerticalBlockBorderWrapper"]:has(.prompt-card-summary) button[kind="secondary"]:hover {
    background: rgba(59, 107, 165, 0.2) !important;
    border-color: var(--primary-blue) !important;
}
</style>
"""
