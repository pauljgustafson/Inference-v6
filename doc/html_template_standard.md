
# 🧩 Inference HTML Template Standards (Jinja + Flask)

**Version:** 1.1  
**Primary Audience:** Frontend & Flask template authors  
**Purpose:** Ensure consistent, accessible, and maintainable HTML templates across the Inference Flask app.

---

## 🎯 Principles
- **Semantic HTML first**: use `<main>`, `<header>`, `<section>`, `<nav>`, `<table>` appropriately.
- **Single source of layout**: inherit from `templates/base.html` and define `{% block content %}` only.
- **Keep logic out of templates**: light conditionals/loops are OK; heavy logic stays in `services/` or views.
- **Accessibility (a11y)**: meaningful labels, roles, focus states, and visible button text.
- **No inline styles** in templates (except tiny, temporary dev helpers). Prefer `static/styles.css`.
- **Consistent naming**: Use BEM-like classes for structure/components (e.g., `.topbar`, `.status`, `.table`, `.btn`).

---

## 📱 Mobile-First Context (iPhone Primary)
- Primary design target: **iPhone** (375–430 px viewport width).
- Pages must render correctly and comfortably on small screens first; scale up with media queries.
- Ensure tap targets ≥ **44×44 px** (Apple HIG). Use meaningful, visible labels on buttons/links.
- Avoid horizontal scrolling; content should flow vertically in single-column layouts.
- Use relative units (e.g., `rem`, `%`) and the system font stack for a native-feel reading experience.

---

## 🧱 Template Organization
```
app/templates/base.html               # global shell + header/footer + CSS link
app/blueprints/<phase>/templates/     # per-phase pages (kickoff.html, allocate.html, etc.)
app/blueprints/start/templates/       # new_game.html, join.html, lobby.html
```
- Pages **must** `{% extends 'base.html' %}` and fill `{% block content %}`.
- Shared partials can live under `app/templates/partials/` (e.g., `flash.html`).

---

## 🧩 Base Template Contract
`base.html` exposes these Jinja globals/variables:
- `header_title(game)` → game title
- `quarter_label(game)` → `Q{quarter} {year}`
- `current_activity(game)` → `Kickoff|Allocate|Develop|Close`
- `waiting_on_list(game)` → list of company names
- `refresh_endpoint(game)` → endpoint used by the header Refresh button

**Must include:**
```html
<link rel="stylesheet" href="{{ url_for('static', filename='styles.css') }}">
```
…and render a top header and a `<main class="container">` wrapper.

---

## 🧭 Anatomy of a Page Template
```jinja
{% extends 'base.html' %}

{% block content %}
  <!-- === Page Title === -->
  <h2>Allocate</h2>

  <!-- === Allocate Form === -->
  <form method="post" action="{{ url_for('allocate.submit', game_id=game.id) }}">
    <fieldset>
      <legend class="visually-hidden">Allocate resources</legend>
      <!-- inputs -->
    </fieldset>

    <!-- === Actions === -->
    <div class="actions">
      <button class="btn" type="submit">Submit Allocation</button>
    </div>
  </form>

  <!-- === Done Acknowledgment === -->
  <form method="post" action="{{ url_for('allocate.ok', game_id=game.id) }}" class="mt-2">
    <button class="btn btn-secondary" type="submit">OK (I'm Done)</button>
  </form>
{% endblock %}
```
**Guidelines:**
- Prefer `<fieldset>` + `<legend>` for grouped controls.
- Use `<label for="…">` for every input; include `id` on inputs.
- Use `type="submit"` buttons; avoid `<a>` for actions.
- Avoid nested `<form>` tags—use separate forms for distinct actions.

---

## 📋 Tables
- Use tables **only** for tabular data (e.g., close statement, transaction log).
- Always include `<thead>`, `<tbody>`, and header `<th scope="col">` cells.
- Add `aria-live="polite"` to dynamic summaries where helpful.

Example:
```html
<table class="table">
  <thead>
    <tr>
      <th scope="col">Resource</th>
      <th scope="col">Opening</th>
      <th scope="col">Δ</</th>
      <th scope="col">Closing</th>
    </tr>
  </thead>
  <tbody>
    {% for row in rows %}
      <tr>
        <td>{{ row.name }}</td>
        <td class="num">{{ row.open }}</td>
        <td class="num">{{ row.delta }}</td>
        <td class="num">{{ row.close }}</td>
      </tr>
    {% endfor %}
  </tbody>
</table>
```

---

## ✅ Jinja Conventions
- Use `{{ … }}` for variables, `{% … %}` for control flow.
- Keep filters simple: `|capitalize`, `|join(", ")`, `|default("—")`.
- Favor `url_for('bp.endpoint', **params)` over hardcoded URLs.
- Avoid large `{% set … %}` data blobs—compute in the view.

---

## ✏️ Formatting & Section Comments (Readability)
- Indentation: **4 spaces** in HTML/Jinja templates.
- Max line length: ~100 chars where feasible.
- Separate logical sections with one-line comments:
```html
<!-- === Header Section === -->
<!-- === Allocation Form === -->
<!-- === Results Table === -->
```
- For long loops/blocks, optionally add inline notes:
```jinja
{% for product in products %}  {# Start Product Row #}
```

---

## ♿ Accessibility Checklist
- Labels connected to inputs via `for`/`id`.
- Keyboard navigable; visible focus styles.
- Buttons have discernible text (not only icons).
- Sufficient color contrast (WCAG AA).
- Use `.visually-hidden` utility for screen-reader-only labels.

---

## 🚫 Anti-Patterns
- Inline CSS/JS.
- Business logic in templates.
- Deeply nested conditionals/loops.
- Using `<div>`s for actual tables or forms.

---

## 🔗 See Also
- **CSS Style Guide** (`docs/css_style_standard.md`): variables, components, utilities, and iPhone-specific notes.
