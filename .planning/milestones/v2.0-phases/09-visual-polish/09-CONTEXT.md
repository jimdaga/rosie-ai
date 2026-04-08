# Phase 9: Visual Polish - Context

**Gathered:** 2026-04-07
**Status:** Ready for planning

<domain>
## Phase Boundary

Distinctive visual design that differentiates Rosie from generic Streamlit apps. Custom CSS theme with unified color palette, typography, component styling, and polished loading/error states. Consolidate scattered CSS into a single theme module. No new features or capabilities — purely cosmetic.

</domain>

<decisions>
## Implementation Decisions

### Color palette & identity
- **Cool blue-slate palette** — refined upgrade from the current generic #4A90D9
  - Primary: `#3B6BA5` (deep blue)
  - Accent: `#5BA4B5` (muted teal)
  - Success: `#4CAF7D` (sage green)
  - Dark background: `#151921`
  - Light background: `#F4F6F9`
  - Text: cool gray tones
- **Both dark and light themes equally polished** — CSS variables for all theme-aware values
- **Sidebar branding**: Replace current PIL-generated logo with CSS-styled HTML text logo — more flexible for color/hover, no image generation overhead
- **Rosie mascot stays pinned bottom-right** — polish with subtle opacity/hover treatment

### Typography & spacing
- **Font choice: Claude's Discretion** — pick a font that complements the cool blue-slate palette
- **Balanced density** — moderate spacing, comfortable and organized
  - Page padding: 1.5-2rem
  - Card padding: 1rem
  - Line height: 1.5
  - Element gap: 0.5-0.75rem

### Component styling
- **Card/tile style: Claude's Discretion** — pick a style that avoids AI cliches (purple gradients, nested cards, glassmorphism overuse) and fits the blue-slate palette
- **Interactive controls: Claude's Discretion** — pick a control style (buttons, tabs, inputs) that complements the card styling choice
- Avoid: purple gradients, Inter font, nested card patterns, generic dashboard aesthetics

### Loading & error states
- **Skeleton loaders** for loading states — gray placeholder shapes matching content layout with subtle shimmer sweep animation
  - Dashboard tiles: shimmer rectangles
  - Task list: 3-4 gray rows
  - Calendar: grid with gray blocks
  - Chat: pulsing dots
- **Minimal + functional error/empty states** — muted gray text centered for empty states, red-tinted banner with brief message + retry for errors, technical details collapsed
- **Subtle CSS transitions** (150-200ms) on hover, focus, and state changes — smooth color shifts, opacity fades, no flashy animations

### CSS organization
- **Single theme file/module** — consolidate all CSS into one place with theme variables and global styles. Page files only add page-specific overrides.

### Claude's Discretion
- Font family selection (must complement blue-slate palette)
- Card/tile visual treatment (borders, shadows, radius, hover effects)
- Button/tab/input styling approach
- Exact shimmer animation implementation within Streamlit constraints
- Heading hierarchy and text size scale
- Icon treatment beyond existing Material icons
- Exact transition properties and easing curves

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project requirements
- `.planning/REQUIREMENTS.md` — UIDN-04 (custom CSS theme with distinctive color palette)
- `.planning/ROADMAP.md` — Phase 9 success criteria (4 items)

### Prior phase context
- `.planning/phases/05-multi-page-foundation-tile-homepage/05-CONTEXT.md` — Multi-page navigation, tile layout, sidebar branding (PIL logo to replace), Rosie mascot deferred to Phase 9
- `.planning/phases/06-enhanced-task-management/06-CONTEXT.md` — Task page CSS patterns (compact rows, left-aligned buttons, detail separator)

### Existing CSS locations (to consolidate)
- `src/local_agent/app.py` — Global CSS (~80 lines): sidebar layout, card padding, suggestion chips, main content padding, mascot pinning
- `src/local_agent/pages/chat.py` — `_CHAT_CSS`: assistant avatar blue background
- `src/local_agent/pages/tasks.py` — `_TASK_LIST_CSS`: task row spacing, detail separator, button alignment
- `src/local_agent/pages/calendar.py` — `_CALENDAR_CSS`: grid layout, time slots, day headers, event cells
- `src/local_agent/pages/home.py` — Inline styles: past-event dimming, stat values, badge, empty states

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/local_agent/assets/rosie.webp` — Mascot image, currently base64-encoded and pinned bottom-right
- `src/local_agent/app.py` — Theme detection logic (`st.get_option("theme.base")`) already handles dark/light switching
- Material icons already used for navigation (dashboard, chat, task_alt, calendar_month, settings)

### Established Patterns
- `st.markdown(css_string, unsafe_allow_html=True)` for custom CSS injection
- `_CSS` constants at top of page files for page-specific styles
- `var(--text-color)`, `var(--background-color)`, `var(--secondary-background-color)` — Streamlit's built-in CSS variables
- PIL-based logo generation with dark/light variants (to be replaced with HTML)
- `@st.cache_resource` for singleton resources

### Integration Points
- `app.py` — Main entry point where global CSS is injected. Theme file would be imported and injected here.
- Each page file — Remove page-level CSS constants, keep only truly page-specific overrides
- Sidebar branding section in `app.py` (lines 46-85) — Replace PIL logo with styled HTML
- Streamlit's `.streamlit/config.toml` — Can set theme.base, primaryColor, backgroundColor, etc.

</code_context>

<specifics>
## Specific Ideas

- User explicitly chose skeleton loaders over simple spinners — wants the polished feel of seeing content shapes before data loads
- User wants both themes equally polished — no "dark-first" or "light-first" compromise
- Transitions should be subtle (150-200ms), not flashy — professional feel
- Error states should be minimal: no illustrations, no friendly mascot messages. Plain language + retry button. Technical details collapsed.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 09-visual-polish*
*Context gathered: 2026-04-07*
