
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

def _pending_player_ids(game: Dict[str, Any], phase: Optional[str] = None) -> List[str]:
    bucket = _ensure_progress_bucket(game, phase)
    done = bucket.get("done") or set()
    return [pid for pid in _players_list(game) if pid not in done]

# ---------- Mode + permissions ----------

def get_phase_mode(game: Dict[str, Any]) -> str:
    code = game.get("phase")
    meta = (phases_mod.PHASE_DEFINITIONS or {}).get(code, {})
    mode = meta.get("mode")
    if not mode:
        mapping = {"solo_darling":"single_mode", "simul_all":"simultaneous", "round_robin":"sequential"}
        legacy = getattr(phases_mod, "PHASE_MODES", {}).get(code)
        mode = mapping.get(legacy, "simultaneous")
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
    mode = get_phase_mode(game)
    active_pid = _active_player(game) if mode in ("sequential", "single_mode") else None
    players_map = game.get("players", {}) or {}
    done = _ensure_progress_bucket(game).get("done") or set()
    players_list = [{"id": pid, "name": pdata.get("company_name", pid)} for pid, pdata in players_map.items()]
    vm = {
        "phase": game.get("phase"),
        "mode": mode,
        "market_darling_id": game.get("market_darling_id"),
        "active_player_id": active_pid,
        "is_active_viewer": (viewer_id == active_pid) or (mode == "simultaneous"),
        "pending_player_ids": _pending_player_ids(game),
        "viewer_id": viewer_id,
        "players_list": players_list,
        "players_by_id": players_map,  # provided for convenience; templates should prefer players_list
        "my_submission": None,
        "players": players_list,  # back-compat so existing templates using 'players' still work
        "outcome": None,
    }
    return vm

def advance_phase(game: Dict[str, Any]) -> None:
    current = game.get("phase")
    if current is None:
        return
    nextp = phases_mod.next_phase(current)
    game["phase"] = nextp
    _dbg(f"FLOW advance_phase: game={game.get('id')} {current} -> {nextp}")
