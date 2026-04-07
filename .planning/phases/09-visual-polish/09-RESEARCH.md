# Phase 9: Visual Polish - Research

**Researched:** 2026-04-07
**Domain:** Streamlit custom CSS theming, visual design systems, loading states
**Confidence:** HIGH

## Summary

Phase 9 implements distinctive visual design for a Streamlit app using custom CSS injection, consolidating ~200+ lines of scattered inline styles into a unified theme module. The core challenge is working within Streamlit's constraints (no direct HTML/CSS access, must use `st.markdown()` injection) while achieving professional polish that avoids AI design clichés.

Research confirms Streamlit's `st.markdown(css_string, unsafe_allow_html=True)` remains the standard CSS injection method, supplemented by `.streamlit/config.toml` for theme foundation. The project already uses this pattern effectively (app.py has ~80 lines, pages have ~50-80 lines each). Consolidation into a single theme module with CSS variables will enable consistent styling across dark/light themes.

**Primary recommendation:** Create `src/local_agent/theme.py` module exporting CSS strings organized by concern (colors, typography, components, animations), then import and inject in app.py. Use CSS custom properties for all theme-aware values, targeting elements via `data-testid` selectors (proven stable since they're test identifiers, less likely to change than generated class names).

## Phase Requirements

<phase_requirements>

| ID | Description | Research Support |
|----|-------------|-----------------|
| UIDN-04 | App has distinctive visual design with custom CSS (not default Streamlit theme) | Custom CSS injection via st.markdown(), config.toml theme variables, consolidated theme module, blue-slate color palette, professional typography choices, polished component styling |

</phase_requirements>

## User Constraints

<user_constraints>

### Locked Decisions (from CONTEXT.md)

**Color palette & identity**
- Cool blue-slate palette — refined upgrade from current generic #4A90D9
  - Primary: `#3B6BA5` (deep blue)
  - Accent: `#5BA4B5` (muted teal)
  - Success: `#4CAF7D` (sage green)
  - Dark background: `#151921`
  - Light background: `#F4F6F9`
  - Text: cool gray tones
- Both dark and light themes equally polished — CSS variables for all theme-aware values
- Sidebar branding: Replace current PIL-generated logo with CSS-styled HTML text logo
- Rosie mascot stays pinned bottom-right — polish with subtle opacity/hover treatment

**Typography & spacing**
- Balanced density — moderate spacing, comfortable and organized
  - Page padding: 1.5-2rem
  - Card padding: 1rem
  - Line height: 1.5
  - Element gap: 0.5-0.75rem

**Loading & error states**
- Skeleton loaders for loading states — gray placeholder shapes with subtle shimmer sweep animation
- Minimal + functional error/empty states — muted gray text for empty, red-tinted banner for errors
- Subtle CSS transitions (150-200ms) on hover, focus, state changes

**CSS organization**
- Single theme file/module — consolidate all CSS into one place

### Claude's Discretion

- Font family selection (must complement blue-slate palette)
- Card/tile visual treatment (borders, shadows, radius, hover effects)
- Button/tab/input styling approach
- Exact shimmer animation implementation within Streamlit constraints
- Heading hierarchy and text size scale
- Icon treatment beyond existing Material icons
- Exact transition properties and easing curves

### Deferred Ideas (OUT OF SCOPE)

None — discussion stayed within phase scope

</user_constraints>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| streamlit | (installed) | Web app framework | Already project dependency — CSS injection via st.markdown() |
| CSS custom properties | Native | Theme variables | Cross-browser standard, perfect for dark/light theme switching |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| Google Fonts | CDN | Web typography | Free, fast CDN, extensive professional fonts |
| PIL (Pillow) | (installed) | Logo generation (to replace) | Currently used but being replaced with CSS-styled HTML |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| st.markdown() CSS | st.html() | st.html() recommended by docs for HTML-only content, but st.markdown() works fine for CSS <style> blocks |
| Google Fonts | System fonts | System fonts are faster (no CDN) but less distinctive |
| CSS custom properties | Hardcoded colors | Hardcoded colors simpler but can't adapt to theme switching |

**Installation:**
```bash
# No new dependencies required — all CSS/HTML features are native or via existing streamlit package
```

**Version verification:**
Streamlit already in project dependencies (pyproject.toml line 22). No version constraint specified, current release is latest stable.

## Architecture Patterns

### Recommended Project Structure
```
src/local_agent/
├── theme.py              # NEW: Consolidated CSS theme module
├── app.py                # Import theme, inject CSS once
├── pages/
│   ├── chat.py          # Remove _CHAT_CSS, page-specific only
│   ├── tasks.py         # Remove _TASK_LIST_CSS
│   ├── calendar.py      # Remove _CALENDAR_CSS
│   └── home.py          # Remove inline styles
└── assets/
    └── rosie.webp       # Existing mascot image
```

### Pattern 1: Centralized Theme Module

**What:** Single theme.py module exports CSS strings organized by concern
**When to use:** Any multi-page Streamlit app with custom styling
**Example:**
```python
# src/local_agent/theme.py
def get_theme_css() -> str:
    """Return consolidated CSS theme — call once in app.py."""
    return """
    <style>
    :root {
        /* Color palette */
        --primary-blue: #3B6BA5;
        --accent-teal: #5BA4B5;
        --success-green: #4CAF7D;
        --dark-bg: #151921;
        --light-bg: #F4F6F9;
        
        /* Spacing system */
        --page-padding: 1.75rem;
        --card-padding: 1rem;
        --gap-sm: 0.5rem;
        --gap-md: 0.75rem;
        
        /* Typography */
        --line-height: 1.5;
        
        /* Transitions */
        --transition-quick: 150ms cubic-bezier(0.4, 0, 0.2, 1);
        --transition-smooth: 200ms cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    /* Global font import */
    @import url('https://fonts.googleapis.com/css2?family=Work+Sans:wght@400;500;600&display=swap');
    
    body {
        font-family: 'Work Sans', -apple-system, sans-serif;
        line-height: var(--line-height);
    }
    
    /* Component styles... */
    </style>
    """

# src/local_agent/app.py
from local_agent.theme import get_theme_css

st.set_page_config(...)
st.markdown(get_theme_css(), unsafe_allow_html=True)
# ... rest of app
```

### Pattern 2: CSS Variable Theme Switching

**What:** Use CSS custom properties for all theme-aware values, switch via media query or .streamlit/config.toml
**When to use:** Supporting both dark and light themes
**Example:**
```css
/* Define colors for both themes */
:root {
    /* Light theme defaults */
    --bg-primary: #F4F6F9;
    --bg-secondary: #FFFFFF;
    --text-primary: #1A1A1A;
    --text-secondary: #666666;
}

/* Dark theme overrides (user preference OR Streamlit's theme.base) */
@media (prefers-color-scheme: dark) {
    :root {
        --bg-primary: #151921;
        --bg-secondary: #1E222A;
        --text-primary: #E8E8E8;
        --text-secondary: #A0A0A0;
    }
}

/* Components reference variables */
.card {
    background: var(--bg-secondary);
    color: var(--text-primary);
    transition: all var(--transition-smooth);
}
```

### Pattern 3: Skeleton Loader with Shimmer

**What:** Gray placeholder boxes with CSS gradient animation sweeping across
**When to use:** Loading states for dashboard tiles, task lists, calendar grids
**Example:**
```css
/* Skeleton base */
.skeleton {
    background: linear-gradient(
        90deg,
        rgba(200, 200, 200, 0.15) 0%,
        rgba(200, 200, 200, 0.25) 50%,
        rgba(200, 200, 200, 0.15) 100%
    );
    background-size: 200% 100%;
    animation: shimmer 1.5s ease-in-out infinite;
    border-radius: 4px;
}

@keyframes shimmer {
    0% { background-position: 200% 0; }
    100% { background-position: -200% 0; }
}

/* Dashboard tile skeleton */
.skeleton-tile {
    height: 120px;
    margin-bottom: 1rem;
}

/* Task row skeleton */
.skeleton-task {
    height: 40px;
    margin-bottom: 0.5rem;
}
```

**Source:** [Synchronized Pure CSS Skeleton Loader (2026)](https://freefrontend.com/code/synchronized-pure-css-skeleton-loader-2026-01-22/), [Simple Skeleton Loaders — Mat Simon](https://www.matsimon.dev/blog/simple-skeleton-loaders)

### Pattern 4: Streamlit Element Targeting via data-testid

**What:** Target Streamlit components using `data-testid` attributes or `.st-key-*` classes
**When to use:** Styling specific Streamlit widgets without affecting others
**Example:**
```css
/* Target sidebar navigation items */
[data-testid="stSidebarNavItems"] {
    flex: 1;
    display: flex;
    flex-direction: column;
}

/* Target specific component by key */
.st-key-dashboard-quick-ask input {
    font-size: 1rem;
    padding: 0.75rem;
}

/* Target all buttons of a specific kind */
button[data-testid="stBaseButton-secondary"][kind="secondary"] {
    border-radius: 1rem;
    transition: opacity var(--transition-quick);
}
```

**Source:** [Streamlit CSS data-testid selector targeting (2026)](https://discuss.streamlit.io/t/how-to-target-data-testid-stsidebarnavitems-with-css/87868), [Professional Streamlit Styling with CSS (Jan 2026)](https://medium.com/@jonathan.alles/professional-streamlit-styling-with-css-and-st-yled-e5c470deaf46)

### Anti-Patterns to Avoid

- **Scattered CSS constants** — Don't define `_CSS` constants at the top of each page file. Consolidate into theme module.
- **Hardcoded colors** — Don't use hex values directly in CSS rules. Use CSS variables for theme consistency.
- **Purple gradients / glassmorphism overload** — AI design clichés that scream "generic AI app". User explicitly wants to avoid these.
- **emotion-cache classes** — Don't target `.st-emotion-cache-*` classes (dynamically generated, unstable). Use `data-testid` or `.st-key-*` instead.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Web fonts | Self-host font files, manage @font-face | Google Fonts CDN | Global CDN, browser caching, automatic format selection (WOFF2, TTF), free professional fonts |
| Theme switching | Manual JavaScript theme toggle | CSS custom properties + media queries | Native browser support, no JS needed, works with Streamlit's theme detection |
| Loading spinners | Custom SVG spinner animations | Skeleton loaders | Modern UX standard (2026), shows content structure, feels faster than generic spinner |
| Color palette | Pick colors manually | Use established palette from CONTEXT.md | User already decided, tested combination |

**Key insight:** Streamlit apps are Python-rendered, so JavaScript-heavy solutions (React-style theme toggles, client-side routing) don't apply. Stick to CSS-only patterns that work with server-rendered HTML.

## Common Pitfalls

### Pitfall 1: CSS Injection Timing
**What goes wrong:** Injecting CSS in page files causes duplicate `<style>` tags and conflicting rules
**Why it happens:** Each page re-imports and re-executes CSS injection
**How to avoid:** Inject theme CSS ONCE in app.py (main entry point), before st.navigation() runs
**Warning signs:** Browser DevTools shows multiple identical `<style>` blocks

### Pitfall 2: Theme Detection Edge Cases
**What goes wrong:** `st.get_option("theme.base")` returns None or empty, causing theme variables to fail
**Why it happens:** Streamlit config not set, or user manually toggles theme in UI
**How to avoid:** Provide fallback logic checking `theme.backgroundColor` or use CSS media queries as backup
**Warning signs:** Theme variables undefined, styles fall back to browser defaults

```python
# Good: Fallback logic
_theme_base = st.get_option("theme.base")
_bg_color = st.get_option("theme.backgroundColor")
if _theme_base == "dark":
    _is_dark = True
elif _theme_base == "light":
    _is_dark = False
elif _bg_color and _bg_color.lower() not in ("#ffffff", "#fff", "white"):
    _is_dark = True  # Infer from background color
else:
    _is_dark = False  # Default to light
```

### Pitfall 3: Shimmer Animation Performance
**What goes wrong:** Heavy gradient animations cause jank on low-end devices
**Why it happens:** Animating background-size or background-position forces repaint on every frame
**How to avoid:** Use `will-change: background-position` for GPU acceleration, keep animation duration >= 1.5s for smooth effect
**Warning signs:** Choppy animation on mobile, CPU spikes in DevTools performance tab

### Pitfall 4: Font Loading Flash
**What goes wrong:** Text renders in fallback font, then jumps when Google Font loads
**Why it happens:** Google Fonts loaded asynchronously, browser shows fallback first
**How to avoid:** Use `font-display: swap` in @import (Google Fonts includes this by default with `&display=swap` param), choose fallback font with similar metrics
**Warning signs:** Visible text reflow/jump after page load

### Pitfall 5: Streamlit Widget Specificity Wars
**What goes wrong:** Custom CSS overridden by Streamlit's inline styles
**Why it happens:** Streamlit generates inline styles with high specificity
**How to avoid:** Use `!important` sparingly, prefer more specific selectors (e.g., `div[data-testid="stButton"] > button` instead of just `button`)
**Warning signs:** CSS rules in DevTools crossed out, "inline style" winning

### Pitfall 6: Dark Mode Color Contrast
**What goes wrong:** Text unreadable in dark mode (too low contrast)
**Why it happens:** Colors chosen for light mode, not tested in dark
**How to avoid:** Test both themes with WCAG contrast checker, use separate variables for dark/light text colors
**Warning signs:** Gray-on-gray text, user complaints about readability

**WCAG requirement:** Text must have at least 4.5:1 contrast ratio with background (AA standard)

**Source:** [Quick and Easy Dark Mode with CSS Custom Properties](https://css-irl.info/quick-and-easy-dark-mode-with-css-custom-properties/)

## Code Examples

Verified patterns from official sources and current codebase:

### Injecting Theme CSS (Existing Pattern from app.py)
```python
# Source: src/local_agent/app.py (lines 122-204)
st.markdown("""
<style>
/* --- Sidebar logo sizing + top padding --- */
[data-testid="stSidebarHeader"] {
    padding-top: 1.25rem;
    padding-bottom: 0.75rem;
}

/* --- Reduce whitespace above main content --- */
.stMainBlockContainer {
    max-width: 100% !important;
    padding-top: 1rem !important;
    padding-left: 2rem;
    padding-right: 2rem;
}
</style>
""", unsafe_allow_html=True)
```

### Google Fonts Import
```css
/* Import font family with weights */
@import url('https://fonts.googleapis.com/css2?family=Work+Sans:wght@400;500;600&display=swap');

/* Apply to body and headings */
body, h1, h2, h3, h4, h5, h6 {
    font-family: 'Work Sans', -apple-system, BlinkMacSystemFont, sans-serif;
}
```

**Source:** [Best Google Fonts for 2026 (Work Sans featured)](https://www.jukeboxprint.com/blog/best-google-fonts)

### CSS Transitions Best Practices
```css
/* Quick transitions for hovers (150ms) */
button {
    transition: opacity 150ms cubic-bezier(0.4, 0, 0.2, 1);
}
button:hover {
    opacity: 0.9;
}

/* Smooth transitions for layout changes (200ms) */
.card {
    transition: all 200ms cubic-bezier(0.4, 0, 0.2, 1);
}
.card:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}
```

**Source:** [CSS Transitions Guide - Timing & Performance](https://design.dev/guides/css-transitions/), [Ten tips for better CSS transitions and animations](https://joshcollinsworth.com/blog/great-transitions)

### Error State Banner (Minimal Design)
```css
/* Minimal error banner — red tint, brief message */
.error-banner {
    background: rgba(244, 67, 54, 0.1);
    border-left: 4px solid #f44336;
    padding: 1rem 1.25rem;
    margin: 1rem 0;
    border-radius: 4px;
    color: var(--text-primary);
}

.error-banner strong {
    color: #d32f2f;
    font-weight: 600;
}

/* Empty state — muted gray, centered */
.empty-state {
    text-align: center;
    padding: 2rem 1rem;
    color: rgba(128, 128, 128, 0.7);
}
```

**Source:** [Error State Design Patterns (Figr Design 2026)](https://figr.design/blog/error-state-design-patterns-bfd69), [CSS Alerts Code Examples (Alvaro Trigo)](https://alvarotrigo.com/blog/css-alerts/)

### Replacing PIL Logo with CSS-Styled HTML
```python
# Before: PIL-generated logo (app.py lines 46-85)
def _make_logo(text_color):
    logo = Image.new("RGBA", (200, 52), (0, 0, 0, 0))
    ImageDraw.Draw(logo).text((4, 2), "Rosie", fill=text_color, font=_font)
    # ... save to buffer, return bytes

# After: HTML text logo with CSS styling
st.markdown("""
<style>
.brand-logo {
    font-family: 'Work Sans', sans-serif;
    font-size: 2rem;
    font-weight: 600;
    color: var(--primary-blue);
    letter-spacing: -0.02em;
    transition: color var(--transition-quick);
}
.brand-logo:hover {
    color: var(--accent-teal);
}
</style>
<div class="brand-logo">Rosie</div>
""", unsafe_allow_html=True)
```

### Rosie Mascot Polish (Opacity + Hover)
```css
/* Current: Fixed position, no interactivity (app.py lines 87-95) */
/* Polished version: Subtle opacity, hover effect */
.rosie-mascot {
    position: fixed;
    bottom: 0.5rem;
    right: 0.5rem;
    z-index: 1;
    opacity: 0.75;
    transition: opacity var(--transition-smooth), transform var(--transition-smooth);
}

.rosie-mascot:hover {
    opacity: 1;
    transform: scale(1.05);
}
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `st.markdown()` only | `st.html()` for HTML-only | Streamlit 1.16+ (2023) | Docs recommend st.html() for non-Markdown HTML, but st.markdown() still works fine |
| Manual theme toggle JS | `light-dark()` CSS function | CSS spec 2026, Chrome 123+ | Native browser support for theme-aware colors without media queries |
| Generic spinners | Skeleton loaders | UX trend 2024-2026 | Better perceived performance, shows content structure |
| Inter font everywhere | Work Sans, Public Sans, DM Sans | Design trend 2025-2026 | Avoiding AI design clichés, more distinctive typography |

**Deprecated/outdated:**
- `st.beta_set_page_config()`: Replaced by `st.set_page_config()` (stable API)
- Targeting `.st-emotion-cache-*` classes: Streamlit regenerates these hashes, unstable for CSS selectors
- Pure black (#000000) dark mode: Causes halation on OLED screens, use dark gray (#151921) instead

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2+ |
| Config file | pyproject.toml (lines 44-46) |
| Quick run command | `pytest tests/ -x` |
| Full suite command | `pytest tests/ --cov` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| UIDN-04 | Theme CSS injected in app.py | unit | `pytest tests/test_theme.py::test_theme_css_structure -x` | ❌ Wave 0 |
| UIDN-04 | CSS variables defined for colors | unit | `pytest tests/test_theme.py::test_css_variables_defined -x` | ❌ Wave 0 |
| UIDN-04 | Font family applied via Google Fonts | unit | `pytest tests/test_theme.py::test_font_import -x` | ❌ Wave 0 |
| UIDN-04 | Skeleton loader CSS includes shimmer animation | unit | `pytest tests/test_theme.py::test_skeleton_loader_css -x` | ❌ Wave 0 |
| UIDN-04 | Page files no longer contain CSS constants | unit | `pytest tests/test_theme.py::test_no_page_css_constants -x` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/test_theme.py -x` (new test file, runs in <5s)
- **Per wave merge:** `pytest tests/test_theme.py --cov` (coverage check)
- **Phase gate:** Full suite green + manual visual inspection in both dark/light themes

### Wave 0 Gaps
- [ ] `tests/test_theme.py` — covers UIDN-04 (theme module structure, CSS variables, font import, skeleton loader, page CSS cleanup)
- [ ] Framework already installed (pytest 9.0.2+ in pyproject.toml)

## Open Questions

1. **CSS-styled logo vs PIL logo for mobile sidebar**
   - What we know: Desktop sidebar is wide (st.logo size="large"), but mobile might collapse to icon only
   - What's unclear: Does Streamlit's responsive sidebar support separate mobile/desktop logos with CSS?
   - Recommendation: Implement HTML logo with media query for mobile breakpoint, test on narrow viewport. Fallback to icon_image param if CSS approach fails.

2. **Shimmer animation browser compatibility**
   - What we know: CSS animations widely supported, but `background-attachment: fixed` has known issues on iOS Safari
   - What's unclear: Will synchronized shimmer (fixed background) work on all target browsers?
   - Recommendation: Start with standard shimmer (per-element animation), only attempt synchronized version if time permits and testing confirms iOS compatibility.

3. **Theme switching detection reliability**
   - What we know: `st.get_option("theme.base")` works when config.toml sets theme, but user can toggle in UI
   - What's unclear: Does UI toggle update `st.get_option()` return value, or only affect CSS variables?
   - Recommendation: Use CSS media queries as primary theme switch mechanism (prefers-color-scheme), treat config.toml as hint only.

## Sources

### Primary (HIGH confidence)
- [Streamlit Theming Configuration](https://docs.streamlit.io/develop/concepts/configuration/theming) - config.toml options, theme variables
- [Streamlit st.markdown() documentation](https://docs.streamlit.io/develop/api-reference/text/st.markdown) - unsafe_allow_html parameter, best practices
- [CSS Transitions Guide - Timing & Performance](https://design.dev/guides/css-transitions/) - 150ms/200ms timing, easing curves
- [Quick and Easy Dark Mode with CSS Custom Properties](https://css-irl.info/quick-and-easy-dark-mode-with-css-custom-properties/) - CSS variable pattern for themes

### Secondary (MEDIUM confidence)
- [Professional Streamlit Styling with CSS and st_yled (Jan 2026)](https://medium.com/@jonathan.alles/professional-streamlit-styling-with-css-and-st-yled-e5c470deaf46) - data-testid targeting, .st-key-* classes
- [How to target data-testid with CSS - Streamlit Forums](https://discuss.streamlit.io/t/how-to-target-data-testid-stsidebarnavitems-with-css/87868) - Stability of data-testid selectors
- [Synchronized Pure CSS Skeleton Loader (Jan 2026)](https://freefrontend.com/code/synchronized-pure-css-skeleton-loader-2026-01-22/) - Advanced shimmer animation technique
- [Simple Skeleton Loaders — Mat Simon](https://www.matsimon.dev/blog/simple-skeleton-loaders) - Basic shimmer implementation
- [Best Google Fonts for 2026](https://www.jukeboxprint.com/blog/best-google-fonts) - Work Sans, Public Sans, Archivo featured
- [Error State Design Patterns (Figr Design)](https://figr.design/blog/error-state-design-patterns-bfd69) - Minimal error banner patterns
- [Why Your AI Keeps Building the Same Purple Gradient Website](https://prg.sh/ramblings/Why-Your-AI-Keeps-Building-the-Same-Purple-Gradient-Website) - AI design clichés to avoid

### Tertiary (LOW confidence)
- [light-dark() CSS function (2026)](https://www.pbrumby.com/2026/02/01/how-ive-used-light-dark-for-light-and-dark-mode/) - Newer browser feature, not yet widely adopted
- [The Most Popular Experience Design Trends of 2026](https://uxdesign.cc/the-most-popular-experience-design-trends-of-2026-3ca85c8a3e3d) - Glassmorphism comeback, handle with caution

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - Streamlit custom CSS via st.markdown() is well-documented, project already uses this pattern
- Architecture: HIGH - Theme module consolidation is straightforward Python refactor, CSS patterns proven in production
- Pitfalls: MEDIUM - Identified from forum discussions and docs, but specific edge cases may surface during implementation
- Validation: HIGH - pytest infrastructure exists, CSS structure is testable via string inspection

**Research date:** 2026-04-07
**Valid until:** 2026-05-07 (30 days - Streamlit API stable, CSS patterns evergreen)
