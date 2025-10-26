
"""
Unified activity/phase progression module for Inference (Phase 3).
Enhancements over Phase 2:
  - Permission guards per mode
  - Idempotent submissions with conflict detection
  - Richer debug prints
  - Read-only outcome for non-active viewers in sequential/single_mode
"""
from __future__ import annotations
import os, json, hashlib
from typing import Any, Dict, Optional, Literal, List, Tuple

from . import phases as phases_mod
from . import state

_FLOW_DEBUG = os.getenv("INFERENCE_FLOW_DEBUG", "").lower() in ("1", "true", "on", "yes")

GO_NEXT: Literal["GO_NEXT"] = "GO_NEXT"
WAIT: Literal["WAIT"] = "WAIT"
NEXT_PLAYER_ACTIVE: Literal["NEXT_PLAYER_ACTIVE"] = "NEXT_PLAYER_ACTIVE"
REJECT_403: Literal["REJECT_403"] = "REJECT_403"
REJECT_409: Literal["REJECT_409"] = "REJECT_409"
SHOW_ACTIVE_READ_ONLY: Literal["SHOW_ACTIVE_READ_ONLY"] = "SHOW_ACTIVE_READ_ONLY"

def _dbg(msg: str) -> None:
    if _FLOW_DEBUG:
        print(msg)

# ---------- Core bucket helpers ----------

def _yk(game: Dict[str, Any]) -> Tuple[int, int]:
    return int(game.get("year")), int(game.get("quarter"))

def _bucket_key(game: Dict[str, Any], phase: Optional[str] = None) -> Tuple[int,int,str]:
    y, q = _yk(game)
    ph = phase or game.get("phase")
    return (y, q, ph)

def _ensure_progress_bucket(game: Dict[str, Any], phase: Optional[str] = None) -> Dict[str, Any]:
    key = _bucket_key(game, phase)
    game.setdefault("activity_progress", {})
    bucket = game["activity_progress"].setdefault(key, {})
    # done set
    done = bucket.get("done")
    if not isinstance(done, set):
        bucket["done"] = set(done or [])
    # submissions dict for idempotency
    subs = bucket.get("submissions")
    if not isinstance(subs, dict):
        bucket["submissions"] = {}
    return bucket

def _players_list(game: Dict[str, Any]) -> List[str]:
    return list((game.get("players") or {}).keys())

def _all_done(game: Dict[str, Any], phase: Optional[str] = None) -> bool:
    bucket = _ensure_progress_bucket(game, phase)
    done = bucket.get("done") or set()
    total = max(1, len(_players_list(game)))
    return len(done) >= total

def _mark_done(game: Dict[str, Any], pid: str, phase: Optional[str] = None) -> None:
    bucket = _ensure_progress_bucket(game, phase)
    bucket["done"].add(pid)
    state.bump_version(game)

def _pending_player_ids(game: Dict[str, Any], phase: Optional[str] = None) -> List[str]:
    bucket = _ensure_progress_bucket(game, phase)
    done = bucket.get("done") or set()
    return [pid for pid in _players_list(game) if pid not in done]

# ---------- Mode + permissions ----------

ALLOWED_MODES = {"simultaneous", "sequential", "single_mode"}
def get_phase_mode(game: Dict[str, Any]) -> str:
    """Return canonical mode string for the current phase.
    Modes: 'simultaneous' | 'sequential' | 'single_mode'.
    Defaults to 'simultaneous' if undefined/invalid, with a warning in dev.
    """
    code = game.get("phase")
    meta = (phases_mod.PHASE_DEFINITIONS or {}).get(code, {})
    mode = meta.get("mode")
    if not mode or mode not in ALLOWED_MODES:
        _log_warn(f"Unknown or missing mode for phase='{code}': {mode!r}; using 'simultaneous'")
        return "simultaneous"
    return mode

def _active_player(game: Dict[str, Any]) -> Optional[str]:
    try:
        return state.current_player(game)
    except Exception:
        return None

def _guard_submit_permissions(game: Dict[str, Any], pid: str, mode: str) -> bool:
    if mode == "single_mode":
        # Only Market Darling
        return pid == game.get("market_darling_id")
    if mode == "sequential":
        # Only the active player
        return pid == _active_player(game)
    # simultaneous: all players allowed
    return True

# ---------- Idempotency helpers ----------

def _payload_hash(payload: Dict[str, Any]) -> str:
    try:
        canon = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    except Exception:
        # Best-effort fallback
        canon = str(payload)
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()

def _store_submission(game: Dict[str, Any], pid: str, payload: Dict[str, Any], phase: Optional[str] = None) -> Tuple[bool, Optional[str]]:
    """Returns (is_duplicate, conflict_reason). Duplicate means identical hash seen before.
    conflict_reason is non-None (e.g., 'payload_mismatch') when an earlier submission exists with a different hash.
    """
    bucket = _ensure_progress_bucket(game, phase)
    subs = bucket["submissions"]
    new_hash = _payload_hash(payload)
    prev = subs.get(pid)
    if prev is None:
        subs[pid] = new_hash
        return (False, None)
    if prev == new_hash:
        return (True, None)
    # payload mismatch vs prior submission
    return (False, "payload_mismatch")

# ---------- Public API ----------

def handle_submit(game: Dict[str, Any], player_id: str, payload: Dict[str, Any]) -> str:
    phase = game.get("phase")
    mode = get_phase_mode(game)
    with state.game_lock(game):
        _ensure_progress_bucket(game, phase)
        # Permissions
        if not _guard_submit_permissions(game, player_id, mode):
            _dbg(f"FLOW submit REJECT_403: game={game.get('id')} phase={phase} mode={mode} viewer={player_id} active={_active_player(game)}")
            return REJECT_403

        # Idempotency
        is_dup, conflict = _store_submission(game, player_id, payload, phase)
        bucket = _ensure_progress_bucket(game, phase)
        already_done = player_id in bucket["done"]
        if already_done and is_dup:
            _dbg(f"FLOW submit WAIT (already done): game={game.get('id')} phase={phase} viewer={player_id}")
            return WAIT
        if conflict:
            _dbg(f"FLOW submit REJECT_409: game={game.get('id')} phase={phase} viewer={player_id}")
            return REJECT_409

        # Main behavior
        if mode == "single_mode":
            _mark_done(game, player_id, phase)
            advance_phase(game)
            _dbg(f"FLOW submit -> GO_NEXT (single_mode): game={game.get('id')} phase={phase}")
            return GO_NEXT

        if mode == "simultaneous":
            _mark_done(game, player_id, phase)
            done_count = len(bucket["done"])
            total = len(_players_list(game))
            _dbg(f"FLOW submit mark_done: {done_count}/{total} done in {phase}")
            if _all_done(game, phase):
                advance_phase(game)
                _dbg(f"FLOW submit -> GO_NEXT (simultaneous): game={game.get('id')} phase={phase}")
                return GO_NEXT
            return WAIT

        if mode == "sequential":
            # Only the active player reaches here (guarded)
            _mark_done(game, player_id, phase)
            if _all_done(game, phase):
                advance_phase(game)
                _dbg(f"FLOW submit -> GO_NEXT (sequential complete): game={game.get('id')} phase={phase}")
                return GO_NEXT
            # rotate
            state.advance_player(game)
            _dbg(f"FLOW submit -> NEXT_PLAYER_ACTIVE: game={game.get('id')} phase={phase} next_active={_active_player(game)}")
            return NEXT_PLAYER_ACTIVE

        return WAIT

def handle_refresh(game: Dict[str, Any], player_id: str) -> str:
    phase = game.get("phase")
    mode = get_phase_mode(game)
    active = _active_player(game)
    pending = _pending_player_ids(game, phase)
    _dbg(f"FLOW refresh: game={game.get('id')} phase={phase} mode={mode} viewer={player_id} active={active} pending={len(pending)}")
    if mode in ("single_mode", "sequential"):
        if player_id != active:
            return SHOW_ACTIVE_READ_ONLY
    return WAIT

def serialize_view_model(game, viewer_id):
    """
    Build a presentation-friendly view model.
    Exposes only high-level, stable fields:
      - phase, mode
      - active_player_id (None if simultaneous)
      - waiting_on_ids (players we are waiting on right now)
      - is_active_viewer (bool)
      - market_darling_id
      - players_list (id/name pairs), players_by_id (for convenience)
      - viewer_id
      - my_submission, outcome (left as-is for page-specific usage)
    """
    mode = get_phase_mode(game)
    active_pid = active_player(game) if mode in ("sequential", "single_mode") else None
    waiting = waiting_on_list(game)
    players_map = game.get("players", {}) or {}
    players_list = [{"id": pid, "name": (players_map.get(pid) or {}).get("company_name", pid)} for pid in players_map.keys()]
    vm = {
        "phase": game.get("phase"),
        "mode": mode,
        "market_darling_id": game.get("market_darling_id"),
        "active_player_id": active_pid,
        "waiting_on_ids": waiting,
        "pending_player_ids": waiting,  # back-compat for any templates expecting this
        "is_active_viewer": (viewer_id == active_pid) or (mode == "simultaneous"),
        "viewer_id": viewer_id,
        "players_list": players_list,
        "players_by_id": players_map,  # convenience
        "my_submission": None,
        "players": players_list,       # back-compat
        "outcome": None,
    }
    return vm

def advance_phase(game: Dict[str, Any]) -> None:
    current = game.get("phase")
    if current is None:
        return
    nextp = phases_mod.next_phase(current)
    game["phase"] = nextp
    state.bump_version(game)
    _dbg(f"FLOW advance_phase: game={game.get('id')} {current} -> {nextp}")

def active_player(game: Dict[str, Any]) -> Optional[str]:
    """Return the single active player id for sequential/single_mode phases.
    For simultaneous phases returns None (many players act in parallel).
    """
    mode = get_phase_mode(game)
    if mode == "single_mode":
        return game.get("market_darling_id")
    if mode == "sequential":
        try:
            return state.current_player(game)
        except Exception:
            return None
    return None

def remaining_players(game: Dict[str, Any]) -> List[str]:
    """For simultaneous phases, return players not yet done in join order.
    For other modes, return [] (use active_player instead).
    """
    mode = get_phase_mode(game)
    if mode != "simultaneous":
        return []
    y, q, phase = game.get("year"), game.get("quarter"), game.get("phase")
    bucket = (game.get("activity_progress") or {}).get((y, q, phase), {}) or {}
    done = bucket.get("done") or set()
    # Allow list or set
    done_ids = set(done) if isinstance(done, (list, set)) else set()
    order = game.get("join_sequence") or list((game.get("players") or {}).keys())
    return [pid for pid in order if pid not in done_ids]

def ready_to_advance(game: Dict[str, Any]) -> bool:
    """Return True if the phase can advance based on mode/progress.
    Conservative default: sequential/single_mode require external trigger;
    simultaneous advances when all players are done.
    """
    mode = get_phase_mode(game)
    if mode == "simultaneous":
        order = game.get("join_sequence") or list((game.get("players") or {}).keys())
        return len(remaining_players(game)) == 0 and len(order) > 0
    # For sequential/single_mode, the caller decides when to advance.
    return False

def waiting_on_list(game: Dict[str, Any]) -> List[str]:
    """Convenience for headers/templates: who are we waiting on right now?"""
    mode = get_phase_mode(game)
    if mode == "simultaneous":
        return remaining_players(game)
    ap = active_player(game)
    return [ap] if ap else []

def get_done_set(game: Dict[str, Any], phase: Optional[str] = None) -> set:
    """Return the in-memory set of done player ids for the (y,q,phase) bucket."""
    bucket = _ensure_progress_bucket(game, phase)
    return bucket.get("done")  # guaranteed set by _ensure_progress_bucket

def is_done(game: Dict[str, Any], player_id: str, phase: Optional[str] = None) -> bool:
    """Return True if player_id is already marked done in (y,q,phase)."""
    return player_id in get_done_set(game, phase)

def mark_done(game: Dict[str, Any], player_id: str, phase: Optional[str] = None) -> None:
    """Idempotently mark a player as done for the (y,q,phase) bucket."""
    done = get_done_set(game, phase)
    done.add(player_id)

def clear_done(game: Dict[str, Any], phase: Optional[str] = None) -> None:
    """Clear the done set for (y,q,phase). Helpful when resetting a phase."""
    bucket = _ensure_progress_bucket(game, phase)
    bucket["done"].clear()


def _log_warn(msg: str):
    # Lightweight warning for dev; replace with logging if desired
    print(f"[flow][warn] {msg}")



def validate_game_struct(game: Dict[str, Any]) -> list[str]:
    """Validate structural invariants for a running game.
    Returns a list of human-readable warnings. In strict mode (env INFERENCE_STRICT_VALIDATE=true),
    raises ValueError if any issues are found.
    Checks:
      - phase is defined in PHASE_DEFINITIONS
      - mode is one of ALLOWED_MODES
      - join_sequence is present and references existing players
      - market_darling_id (if present) exists in players
    """
    warnings: list[str] = []
    phase = game.get("phase")
    phases = set((phases_mod.PHASE_DEFINITIONS or {}).keys())
    if phase not in phases:
        warnings.append(f"Unknown phase '{phase}' (known: {sorted(phases)})")
    # mode check via getter (which warns & defaults)
    mode = get_phase_mode(game)
    if mode not in ALLOWED_MODES:
        warnings.append(f"Mode '{mode}' not in {sorted(ALLOWED_MODES)}")
    players = game.get("players") or {}
    order = game.get("join_sequence") or list(players.keys())
    if not isinstance(order, list) or not order:
        warnings.append("join_sequence missing or empty")
    else:
        missing = [pid for pid in order if pid not in players]
        if missing:
            warnings.append(f"join_sequence includes unknown players: {missing}")
    md = game.get("market_darling_id")
    if md and md not in players:
        warnings.append(f"market_darling_id '{md}' not in players")
    # Strict mode
    if warnings and os.getenv("INFERENCE_STRICT_VALIDATE","").lower() in ("1","true","on","yes"):
        raise ValueError("Game validation failed: " + "; ".join(warnings))
    return warnings

