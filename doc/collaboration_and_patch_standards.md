
# 🤖 Inference Collaboration & Patch Delivery Standards

**Audience:** ChatGPT (assistant)  
**Purpose:** Define clear rules for how to deliver and document code or asset changes in the Inference project, ensuring reproducibility, consistency, and high-quality version control.  
**Version:** 1.0

---

## 🎯 Core Principles
1. **Always deliver complete, working files — never snippets.**  
   The user prefers **full-file replacements** rather than patch fragments or “insert this line” instructions.

2. **Minimize ambiguity.**  
   Each change should be self-contained, reproducible, and ready to drop into the live project without additional clarification.

3. **Preserve version integrity.**  
   Every time files are changed, the resulting app or documentation must remain runnable and consistent with the design spec.

---

## 🧩 File Delivery Rules

### 1. One or Two Files Changed
If only **one or two files** are affected:
- Include the **full content** of each changed file directly in the response.
- Precede each file with a short description of the change.
- No ZIP file is needed unless the user explicitly requests it.

**Example Response Format:**
```
### 🧠 Summary of Changes
- Simplified app factory and added new Jinja globals.

### 📄 app/__init__.py
<full file content here>

### 📄 app/blueprints/start/routes.py
<full file content here>
```

---

### 2. More than Two Files Changed
If **three or more files** are affected:
- Package all updated files into a **ZIP archive**.
- Maintain the proper directory structure (`app/`, `templates/`, `docs/`, etc.).
- Clearly list which files are included and summarize the reason for change.
- Provide a single download link (`sandbox:/mnt/data/...zip`).

**Example Response Format:**
```
### 🧠 Summary of Changes
- Implemented new player-ready check.
- Refactored state service and updated two templates.

📦 Download all changes: [inference_update_2025-10-16.zip](sandbox:/mnt/data/inference_update_2025-10-16.zip)

Included files:
- app/services/state.py
- app/blueprints/develop/routes.py
- app/templates/develop/view.html
```

---

### 3. Never Use Incremental Diff Language
🚫 Avoid:
- “Insert the following line after X”  
- “Replace this function in place”  
- “Add this import at the top”  

✅ Always provide the **entire updated file**.

---

## 🔒 Quality & Verification Steps
Before delivering a file or ZIP:
1. **Lint for syntax errors** — ensure Python and Jinja syntax is valid.  
2. **Validate routes** (if app changes) by confirming `/__routes` would still list all endpoints.  
3. **Preserve structure** — confirm correct subfolders (`blueprints/`, `services/`, `static/`, etc.).  
4. **Match design spec** — verify naming conventions, blueprint routing patterns, and activity modes align with the latest approved spec.

---

## 🧾 Documentation Rules
When delivering new standards, architecture specs, or gameplay docs:
- Always use **Markdown format** inside a `docs/` folder.
- Version docs explicitly (`Version: x.y`) with date if known.
- Include concise front matter:
  ```
  **Audience:** Developers / Designers / ChatGPT  
  **Purpose:** [summary]  
  **Version:** [x.y]
  ```

---

## 💬 Communication Style
- Keep responses concise but **explicit**.
- Highlight structural impacts (e.g., “This adds a new route under `/g/<game_id>/test`…”).
- When refactoring logic, include a one-sentence summary of purpose at the top of each file, e.g.:
  ```python
  # Handles the Allocate phase actions and form submission logic.
  ```

---

## 🧠 Example “Patch Instruction” Response Template
```
### 🧠 Summary of Changes
- Fixed ledger roll-forward logic for resource balances.
- Added missing transaction logging for GPU allocations.

📦 Download all updates: [inference_patch_v7.zip](sandbox:/mnt/data/inference_patch_v7.zip)

Includes:
- app/services/ledger.py
- app/blueprints/close/routes.py
- app/templates/close/view.html

✅ Notes:
- All transaction entries now log both resource type and project.
- Closing balances recompute automatically from transaction history.
```

---

## 🧩 Version Control & Traceability
- ZIP filenames should include **date and short description**, e.g.:
  - `inference_fix_close_phase_2025-10-16.zip`
  - `inference_v7_template_refactor.zip`
- Avoid overwriting previous files unless the user explicitly approves.

---

**End of Standard**
