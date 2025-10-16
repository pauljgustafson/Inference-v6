# 🧭 Inference Flask Route Naming & URL Standard

**Version:** 1.0  
**Purpose:** Establish a consistent, human-readable structure for Flask endpoints and URL rules across all *Inference* blueprints.

---

## 🎯 Goals

- Ensure every route clearly communicates its **purpose** (view, submit, acknowledge, resolve).
- Maintain a predictable **GET/POST pairing** pattern for each activity.
- Support easy refactoring, testing, and `/__routes` introspection.
- Keep game setup (create/join) separate from in-game actions.

---

## 🧱 General Rules

| Type | Naming Convention | Example |
|------|--------------------|--------|
| **GET endpoints** | `<phase>.view` | `allocate.view`, `develop.view` |
| **POST endpoints (submit form)** | `<phase>.submit` | `allocate.submit` |
| **POST endpoints (acknowledge/advance)** | `<phase>.ok` | `kickoff.ok`, `close.ok` |
| **POST endpoints (process logic)** | `<phase>.resolve` | `develop.resolve` |
| **Global setup endpoints** | `start.<verb>.<action>` | `start.new.view`, `start.join.submit` |

> POST endpoint suffixes are semantic — they describe the *player’s action or system intent*, not the HTTP verb.

---

## 🌐 URL Structure

| Scope | Example | Description |
|-------|---------|-------------|
| **Outside game** | `/new`, `/join/<game_id>` | Player is not yet part of the game. |
| **Inside game** | `/g/<game_id>/<phase>` | Player acts within an active game. |
| **Developer tools** | `/__routes` | Prints all registered endpoints for debugging. |
| **Static files** | `/static/...` | Standard Flask static assets. |

> Keep `/join/<game_id>` *outside* `/g/<game_id>` because joining happens before the player belongs to that game.

---

## 🧩 Detailed Endpoint Conventions

### Start Blueprint
| HTTP | URL Rule | Endpoint | Purpose |
|------|----------|----------|---------|
| GET  | `/new` | `start.new.view` | Display “new game” screen |
| POST | `/new` | `start.new.submit` | Create a new game |
| GET  | `/join/<game_id>` | `start.join.view` | Display join screen |
| POST | `/join/<game_id>` | `start.join.submit` | Join an existing game |

### Game Blueprint
| HTTP | URL Rule | Endpoint | Purpose |
|------|----------|----------|---------|
| GET  | `/g/<game_id>` | `game.current` | Redirect player to their current phase |

### Phase Blueprints
| Phase | GET Endpoint | POST Endpoint(s) | Description |
|------|---------------|------------------|-------------|
| **Kickoff** | `kickoff.view` | `kickoff.ok` | Market Darling acknowledges the quarter start |
| **Allocate** | `allocate.view` | `allocate.submit`, `allocate.ok` | Players submit allocations and confirm completion |
| **Develop** | `develop.view` | `develop.resolve` | System resolves events / cards |
| **Close** | `close.view` | `close.ok` | Players confirm end-of-quarter results |

---

## 🧩 Future Expansion

When adding new phases or activities:

1. Add one `.view` (GET) endpoint.  
2. Add one or more semantic POST endpoints (`.submit`, `.ok`, `.resolve`, `.finalize`, etc.).  
3. Register blueprint under `/g/<game_id>/<phase>`.  
4. Verify new routes via `/__routes` printout.

---

## 🧾 Implementation Notes

- Function names can remain descriptive (`def new_game():`), but pass an explicit `endpoint` argument to the decorator if you want a custom endpoint name:

```python
@bp.get("/new", endpoint="new.view")
def new_game():
    ...
```

- The `/__routes` route can print a semicolon-delimited table of all registered routes, sorted by URL Rule and Methods.

---

## ✅ Summary Pattern

**Inside Game:**
```
/g/<game_id>/<phase>          → <phase>.view
/g/<game_id>/<phase>/submit   → <phase>.submit
/g/<game_id>/<phase>/ok       → <phase>.ok
/g/<game_id>/<phase>/resolve  → <phase>.resolve
```

**Outside Game:**
```
/new                          → start.new.view / start.new.submit
/join/<game_id>               → start.join.view / start.join.submit
```

---

## Appendix A — Example Output from `/__routes`

Below is an *example* of the semicolon-delimited `/__routes` printout **after** the naming refactor.  
Columns: `URL Rule; Methods; Module; Function; Endpoint`

```
/; GET; app; index; index
/__routes; GET; app; __routes; __routes
/g/<game_id>; GET; app.blueprints.game.routes; current; game.current
/g/<game_id>/kickoff; GET; app.blueprints.kickoff.routes; view; kickoff.view
/g/<game_id>/kickoff/ok; POST; app.blueprints.kickoff.routes; ok; kickoff.ok
/g/<game_id>/allocate; GET; app.blueprints.allocate.routes; view; allocate.view
/g/<game_id>/allocate/submit; POST; app.blueprints.allocate.routes; submit; allocate.submit
/g/<game_id>/allocate/ok; POST; app.blueprints.allocate.routes; ok; allocate.ok
/g/<game_id>/develop; GET; app.blueprints.develop.routes; view; develop.view
/g/<game_id>/develop/resolve; POST; app.blueprints.develop.routes; resolve; develop.resolve
/g/<game_id>/close; GET; app.blueprints.close.routes; view; close.view
/g/<game_id>/close/ok; POST; app.blueprints.close.routes; ok; close.ok
/join/<game_id>; GET; app.blueprints.start.routes; join_view; start.join.view
/join/<game_id>; POST; app.blueprints.start.routes; join_submit; start.join.submit
/new; GET; app.blueprints.start.routes; new_view; start.new.view
/new; POST; app.blueprints.start.routes; new_submit; start.new.submit
/static/<path:filename>; GET; flask.app; <lambda>; static
```
