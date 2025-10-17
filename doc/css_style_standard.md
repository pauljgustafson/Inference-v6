
# 🎨 Inference CSS Style Guide

**Version:** 1.1  
**Primary Audience:** Frontend developers  
**Purpose:** Provide a consistent, minimal, and extensible styling system for the Inference web app.

---

## 📱 Mobile-First (Primary Target: iPhone)
- Primary design target: **iPhone** (375–430 px viewport width). Design for small screens first.
- Use **relative units** (`rem`, `%`, `vw/vh`) and system font stack for native-feel rendering.
- Tap targets ≥ **44×44 px**; ensure adequate spacing between interactive elements.
- Avoid horizontal scrolling; prefer single-column flows and full-width buttons.
- Use `@media (min-width: …)` for tablets/desktop enhancements only.

```css
/* ===== iPhone-Specific Adjustments ===== */
@media (max-width: 430px) {
  .container { padding: 1rem; }
  .topbar { gap: .5rem; }
  .button, .btn { width: 100%; } /* full-width buttons for thumbs */
}
```

---

## 📁 File & Import Layout
```
app/static/styles.css
```
Optional structure (if you decide to split later):
```
styles.css
  |-- base.css        # resets, typography, colors
  |-- layout.css      # container, grid, header/footer
  |-- components.css  # buttons, tables, forms
  |-- utilities.css   # spacing, text helpers, visually-hidden
```

---

## 🧭 Naming & Organization
- Use BEM-like class names for components: `.btn`, `.btn-secondary`, `.table`, `.topbar`, `.status`.
- Use utility classes for spacing/typography: `.mt-2`, `.mb-3`, `.num`, `.muted`, `.visually-hidden`.
- Map styles to **components** and **utilities**; avoid page-specific one-off classes.

---

## 🧱 Base Rules (suggested defaults)
```css
:root {
  --bg: #111;
  --fg: #eee;
  --muted: #9aa0a6;
  --border: #444;
  --accent: #6cf;
  --surface: #1b1b1b;
  --radius: 10px;
  --space-1: 6px;
  --space-2: 10px;
  --space-3: 16px;
  --space-4: 24px;
}

* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: var(--bg); color: var(--fg); font-family: system-ui, -apple-system, Segoe UI, Roboto, Arial, sans-serif; }

.container { padding: var(--space-4); max-width: 420px; margin: 0 auto; }

.topbar { display:flex; align-items:center; justify-content:space-between; margin-bottom: var(--space-2); }
.brand { font-weight: 700; }
.quarter { text-align:center; flex:1; font-weight: 600; }

.status { display:flex; gap: var(--space-3); margin: var(--space-2) 0 var(--space-3) 0; }

/* Buttons */
.button, .btn {
  display:inline-block;
  padding: 0.8rem 1rem;
  border: 1px solid #8d949e;
  border-radius: var(--radius);
  background: #f5f6f7;
  color: #222;
  text-decoration: none;
  cursor: pointer;
  min-height: 44px; /* iPhone tap target */
}
.btn-secondary { background: var(--surface); color: var(--fg); border-color: var(--border); }
.button:hover, .btn:hover { filter: brightness(0.98); }
.button:focus, .btn:focus { outline: 2px solid var(--accent); outline-offset: 2px; }

/* Tables */
.table { width:100%; border-collapse: collapse; }
.table th, .table td { padding: 10px; border-bottom: 1px solid var(--border); text-align: left; }
.table th { background: #222; }
.table tr:hover td { background: var(--surface); }
.num { text-align: right; }
.muted { color: var(--muted); }

/* Forms */
label { display:block; margin-bottom: 4px; }
input[type="number"], input[type="text"] {
  width: 100%;
  padding: 10px;
  border: 1px solid var(--border);
  background: #181818;
  color: var(--fg);
  border-radius: var(--radius);
  min-height: 44px; /* iPhone tap target */
}
fieldset { border: 1px solid var(--border); border-radius: var(--radius); padding: var(--space-3); }
legend { padding: 0 6px; }

/* Utilities */
.mt-2 { margin-top: var(--space-2); }
.mb-3 { margin-bottom: var(--space-3); }
.visually-hidden {
  position: absolute !important;
  height: 1px; width: 1px;
  overflow: hidden; clip: rect(1px, 1px, 1px, 1px);
  white-space: nowrap;
}
```

---

## ✏️ Formatting & Section Comments (Readability)
- Indentation: **2 spaces** in CSS.
- Leave **one blank line** between logical rule blocks.
- Use section headers to organize the stylesheet:
```css
/* ===== Layout ===== */
/* ===== Components ===== */
/* ===== Buttons ===== */
/* ===== Tables ===== */
/* ===== Forms ===== */
/* ===== Utilities ===== */
```
- Use end-of-line comments for small clarifications:
```css
.table th { background: #222; } /* Header background */
```

---

## ♿ Accessibility
- Maintain visible focus outlines; do not remove them.
- Ensure color contrast ≥ 4.5:1 for body text.
- Support larger text via OS accessibility settings by using relative units.

---

## 🚫 Anti-Patterns
- Inline styles in templates (move to CSS).
- Over-specific selectors (`header .topbar .brand span {...}`).
- Pixel-perfect assumptions; prefer relative units and spacing variables.
- Large commented-out blocks; remove dead code instead.

---

## 🔧 Migration Tips
- If `base.html` currently has inline `<style>`, move those rules into `static/styles.css` under appropriate sections (layout/components/utilities).
- Classify each rule by component (e.g., `topbar`, `status`, `table`, `btn`) to keep the file navigable.
- Use the iPhone media block shown above for device-specific fixes; avoid multiple overlapping breakpoints.

---

## 🔗 See Also
- **HTML Template Standards** (`docs/html_template_standard.md`) for structure, Jinja usage, and a11y.
