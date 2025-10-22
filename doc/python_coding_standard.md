
# 🐍 Inference Python Coding Standards

**Version:** 1.0  
**Purpose:** Ensure clean, consistent, and maintainable Python code across the Inference Flask web application.

---

## 🎯 General Philosophy
- **Readability over cleverness** — prioritize clear, explicit logic.  
- **Functional clarity** — each function should describe *what it does* in 1–2 sentences.  
- **Small, composable functions** — keep code modular to simplify testing and maintenance.  
- **Predictable side effects** — isolate Flask view logic from business logic (`services/` layer).

---

## 🧩 Project Structure
```
app/
  __init__.py          → Flask app factory, blueprint registration, globals
  blueprints/          → Each game phase (kickoff, allocate, develop, close, start)
  services/            → Business logic (state, ledger, compute, utilities, etc.)
  static/              → Shared assets (CSS, JS, images)
  templates/           → Global templates (base.html)
docs/                  → Developer and gameplay documentation
```
### Design Principles
- **Blueprint-centric organization** – each phase has its own isolated routes and templates.
- **Service layer isolation** – business logic (game state, ledger, randomization) is Flask-agnostic.
- **Configurable complexity** – structure allows new activities or metrics to be added easily.

---

## 🧠 Code Style

| Area | Standard |
|------|-----------|
| **Formatting** | [PEP 8](https://peps.python.org/pep-0008/) compliant (4-space indentation, ≤ 100 chars per line). |
| **Naming** | `snake_case` for functions and variables, `CamelCase` for classes, `ALL_CAPS` for constants. |
| **Imports** | Standard library → third-party → local imports; one per line. |
| **Strings** | Use double quotes for text intended for output, single quotes for internal keys. |
| **Docstrings** | Use triple double quotes; each function includes a concise summary of behavior. |
| **Error handling** | Prefer explicit exceptions over silent failures; log errors during gameplay. |
| **Comments** | Explain *why*, not *what*; inline comments are for intent or assumptions. |
| **Data types** | Favor dicts and dataclasses for state representation; JSON-safe serialization. |
| **Randomness** | All random functions use the shared `random` module, seeded per game ID if needed. |

---

## ⚙️ Flask-Specific Conventions

| Area | Convention |
|------|-------------|
| **Blueprint routes** | Always define routes in `routes.py`; import them via `from . import routes` in `__init__.py`. |
| **URL naming** | All game actions under `/g/<game_id>/…`; setup actions `/new`, `/join/<game_id>`. |
| **Endpoint names** | Use `<phase>.<verb>` pattern (`kickoff.view`, `allocate.submit`, `develop.resolve`). |
| **Template globals** | Define via `app.add_template_global()` in `__init__.py` for consistent Jinja use. |
| **State locks** | Use `state.game_lock(game)` context manager to prevent concurrent writes. |
| **Transactions** | Logged in memory, persisted to JSON or SQLite for replay/debugging. |
| **Debug utilities** | `/__routes` prints route table; semicolon-delimited for copy-paste use. |

---

## 🧾 Example Function Docstring
```python
def apply_develop_card(game, player_id, card):
    """
    Apply the effects of a Develop phase card to the player's state.

    This updates cash, resources, and AI product attributes based on card effects,
    and logs each change as a transaction entry.
    """
```

---

## Line length & wrapping
* Soft limit: 100 chars; Hard limit: 120 chars.
* If a line exceeds 100 chars or risks elision in tools, wrap it.
* For function signatures, if parameters won’t fit comfortably in 100 chars, wrap to multiple lines.
* Prefer explicit multi-line formatting for:
    * Long function signatures (break after ( and align).
    * Long f-strings (use multiple concatenated strings or variables).
    * Dict/JSON literals (one key per line, trailing commas).

---

## f-strings & long expressions
* Keep f-strings short; compute complex parts in temp variables.
* Break long conditions across lines with parentheses.

---

## Descriptive names for variables
* Use descriptive names to for variables.
* Example: Instead of is_ro, name the variable is_readonly.

---

## No kludges
* Pick the best approach and then implement that approach consistently within the game. 
* Ask yourselft "What would you do if we were designing this game from scratch? Which approach would you use?"
* 95% of the time I want to go down the "how would you do it if you were designing this from the start" approach. If taking that approach results in a huge amount of changes, bring that to my attention so we can discuss it.

---

## Dict construction & appends 
* Do not inline large dict literals in method calls. Always assign to a local entry first, with one key per line, then append. Example:
    entry = {
        "GameId": game_id,
        "Timestamp": datetime.datetime.now().isoformat(),
        "PlayerId": player_id,
        "Year": year,
        "Quarter": quarter,
        "ActivityId": activity_id,
        "ResourceType": resource_type,
        "Description": description,
        "Amount": amount,
        "TxnId": str(uuid.uuid4()),
    }
    ledger_entries.append(entry)

---

## Avoid Inline or Compressed List Comprehensions with Complex Conditions
* Avoid writing dense one-liners where the filtering logic or return structure is difficult to read. Example:
    def entries_for(game: Dict[str, Any], player_id: str, year: int, quarter: int) -> List[Dict[str, Any]]:
        return [t for t in game.get('transaction_log',
            []) if t['PlayerId'] == player_id and t['Year'] == year and t['Quarter'] == quarter]
* Break the comprehension and logic into multiple clear steps.
* Assign intermediate variables for readability. 
* Use parentheses and one condition per line. Example:
    def entries_for(game: Dict[str, Any], player_id: str, year: int, quarter: int) -> List[Dict[str, Any]]:
        # Return all transactions for the given player and quarter.
        transactions = game.get("transaction_log", [])
        matching = [
            t for t in transactions
            if (
                t["PlayerId"] == player_id
                and t["Year"] == year
                and t["Quarter"] == quarter
            )
        ]
        return matching

---

## ✅ Testing and Logging
- **In-memory state validation** before phase transitions.  
- **Console prints** used for lightweight dev tracing; can migrate to `logging` module later.  
- `/__routes` and debug utilities help ensure all blueprints are registered correctly.

---

## 🔒 Thread Safety
- **Game-level locking** used around all modifying operations:
  ```python
  with state.game_lock(game):
      # Safe mutation
  ```
- Shared state is held in memory with synchronized access per game ID.

---

## 📚 Version History
| Version | Date | Description |
|----------|------|-------------|
| 1.0 | (TBD) | Initial project-wide coding standard created. |
