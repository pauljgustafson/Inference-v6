
# Inference Engine Contract (Phases, Flow, and View-Models)

This document captures the **architecture contract** so gameplay logic stays clean and testable.

## Phase Metadata
- **`app/services/phases.py`**
  - `PHASES_ORDER`: linear progression order (used by `phases.next_phase()`)
  - `PHASE_DEFINITIONS`: canonical map for each phase, e.g.:
    ```python
    {
      "kickoff":  {"code":"kickoff","blueprint":"kickoff","mode":"single_mode"},
      "allocate": {"code":"allocate","blueprint":"allocate","mode":"simultaneous"},
      "develop":  {"code":"develop","blueprint":"develop","mode":"sequential"},
      "close":    {"code":"close","blueprint":"close","mode":"simultaneous"},
    }
    ```
  - **Allowed modes**: `simultaneous`, `sequential`, `single_mode`

## Flow API (single source of truth)
- **Phase / Mode**
  - `get_phase_mode(game) -> str`
- **Turn + Progress**
  - `active_player(game) -> Optional[str]` (sequential/single_mode)
  - `remaining_players(game) -> List[str]` (simultaneous)
  - `mark_done(game, player_id, phase=None)` (idempotent)
  - `get_done_set(game, phase=None) -> set`
  - `ready_to_advance(game) -> bool` (true when all players done in simultaneous)
- **View-Model**
  - `serialize_view_model(game, viewer_id)` returns:
    - `phase`, `mode`
    - `active_player_id`, `waiting_on_ids`
    - `is_active_viewer`, `market_darling_id`
    - `players_list`, `players_by_id`, `viewer_id`
    - `my_submission`, `outcome` (page-specific placeholders)
- **Validation / Guardrails**
  - `validate_game_struct(game) -> list[str]` — warnings; set `INFERENCE_STRICT_VALIDATE=true` to raise

## Controller (Blueprint) Rules
- Blueprints handle routing, phase guards, and rendering only.
- They never:
  - Compute turn order or mode logic directly
  - Read/mutate `activity_progress` — use `flow.mark_done`, `flow.get_done_set`, etc.

## Template Rules
- Templates are "dumb": they render fields from the VM.
- Use `vm.waiting_on_ids`, `vm.is_active_player`, `vm.phase_mode` (or `vm.mode`) to determine display states.
- Avoid peeking into raw `game` internals for turn/progress.

## Data Invariants (validated by `flow.validate_game_struct`)
- `game["phase"]` ∈ `PHASE_DEFINITIONS`
- `get_phase_mode(...)` ∈ {`simultaneous`,`sequential`,`single_mode`}
- `join_sequence` lists valid `players` keys, and is not empty
- If present, `market_darling_id` ∈ `players`

## Dev Tips
- Enable verbose flow debug: `INFERENCE_FLOW_DEBUG=1`
- Enable strict validation: `INFERENCE_STRICT_VALIDATE=true`
