from __future__ import annotations
import threading
from contextlib import contextmanager
from typing import Dict, Any, Optional
from flask import session

# ---- In-memory game registry ----
games: Dict[str, Dict[str, Any]] = {}

# --- Lightweight change versioning ---
def bump_version(game: Dict[str, Any]) -> None:
    game['_version'] = int(game.get('_version', 0)) + 1

# ---- Core helpers ----
def get_game(game_id: str) -> Optional[Dict[str, Any]]:
    return games.get(game_id)

@contextmanager
def game_lock(game: Dict[str, Any]):
    """Thread-safe lock around a game dictionary."""
    lock: threading.Lock = game.setdefault("_lock", threading.Lock())
    lock.acquire()
    try:
        yield
    finally:
        lock.release()

def set_current_player(game_id: str, player_id: str) -> None:
    """Record in Flask session which player is using this browser."""
    player_map = session.get("player_map") or {}
    player_map[game_id] = player_id
    session["player_map"] = player_map

def current_player_id(game_id: str) -> Optional[str]:
    """Return the player id stored in Flask session for this game."""
    return (session.get("player_map") or {}).get(game_id)

# ---- Develop-phase turn helpers (player-based) ----
def set_round_robin_order(game: dict) -> None:
    """Seed turn_order and player_index for the current quarter's Develop phase."""
    y, q = game["year"], game["quarter"]
    order = list(game.get("join_sequence") or [])
    if not order:
        order = list((game.get("players") or {}).keys())

    # Optional rotation if a 'market_darling_id' should start first
    darling = game.get("market_darling_id")
    if darling in order:
        i = order.index(darling)
        order = order[i:] + order[:i]

    key = (y, q, "develop")
    ap = game.setdefault("activity_progress", {})
    ap[key] = {"turn_order": order, "player_index": 0}

def current_player(game: dict) -> Optional[str]:
    """Return the player id whose turn it is in the Develop phase."""
    y, q = game["year"], game["quarter"]
    prog = (game.get("activity_progress") or {}).get((y, q, "develop"), {})
    order = list(prog.get("turn_order") or game.get("join_sequence") or [])
    if not order:
        order = list((game.get("players") or {}).keys())
    if not order:
        return None
    idx = int(prog.get("player_index", 0)) % len(order)
    return order[idx]

def advance_player(game: dict) -> Optional[str]:
    """Advance to the next player's turn (cyclic) and return the new player id."""
    y, q = game["year"], game["quarter"]
    ap = game.setdefault("activity_progress", {})
    prog = ap.setdefault((y, q, "develop"), {})
    order = list(prog.get("turn_order") or game.get("join_sequence") or [])
    if not order:
        order = list((game.get("players") or {}).keys())
    if not order:
        return None
    next_idx = (int(prog.get("player_index", 0)) + 1) % len(order)
    prog["player_index"] = next_idx
    return order[next_idx]

def mark_done(game: Dict[str, Any], y: int, q: int, phase: str, pid: str) -> bool:
    """Mark a player's phase complete. Returns True if all players are done."""
    key = (y, q, phase)
    prog = game.setdefault("activity_progress", {}).setdefault(key, {"done": set()})
    prog["done"].add(pid)
    return len(prog["done"]) >= len(game.get("players", {}))

# --------------- Start of Game helpers --------------- 

def _default_catalogs():
    resources = [
        {'code': 'CASH', 'name': 'Cash', 'unit_cost': None},
        {'code': 'EMPLOYEE', 'name': 'AI Employees', 'unit_cost': 100000},
        {'code': 'GPU', 'name': 'GPUs', 'unit_cost': 15000},
        {'code': 'DATASET', 'name': 'Training Datasets', 'unit_cost': 10000},
    ]
    projects = [
        {'code': 'EDU', 'name': 'AI Product for Education'},
        {'code': 'DEF', 'name': 'AI Product for Defense'},
        {'code': 'FIN', 'name': 'AI Product for Finance'},
        {'code': 'HLTH', 'name': 'AI Product for Healthcare'},
        {'code': 'RESEARCH', 'name': 'AI Research'},
        {'code': 'MLOPS', 'name': 'MLOps'},
        {'code': 'UNASSIGNED', 'name': 'Unassigned'},
    ]
    return resources, projects

def init_new_game(host_company_name: str) -> Dict[str, Any]:
    import uuid
    gid = str(uuid.uuid4())[:6]
    host_id = 'p1'
    resources, projects = _default_catalogs()
    game = {
        'id': gid,
        'year': 2025,
        'quarter': 1,
        'phase': 'lobby',
        'market_darling_id': host_id,
        'players': {host_id: {'id': host_id, 'company_name': host_company_name, 'join_order': 1}},
        'join_sequence': [host_id],
        'resources_catalog': resources,
        'projects_catalog': projects,
        'transaction_log': [],
        '_version': 1,
        'activity_progress': {},
    }
    opening_matrix = _make_opening_matrix_ones(resources, projects)
    game['players'][host_id]['cash_open'] = 1_000_000
    game['players'][host_id]['resources_open'] = opening_matrix
    game['players'][host_id].setdefault('quarters', {})[(game['year'], game['quarter'])] = {
        'cash_open': game['players'][host_id]['cash_open'],
        'resources_open': opening_matrix,
    }
    games[gid] = game
    return game

def _make_opening_matrix_ones(resources, projects):
    codes = [r['code'] for r in resources if r['code'] != 'CASH']
    mat = {}
    for p in projects:
        prow = {}
        for rc in codes:
            prow[rc] = 1
        mat[p['code']] = prow
    return mat

def join_game(game: Dict[str, Any], company_name: str) -> str:
    existing = list(game['players'].keys())
    next_num = max([int(pid[1:]) for pid in existing] + [0]) + 1
    pid = f'p{next_num}'
    game['players'][pid] = {'id': pid, 'company_name': company_name, 'join_order': len(existing)+1}
    game['join_sequence'].append(pid)
    if game.get('phase') == 'lobby':
        resources = game['resources_catalog']
        projects = game['projects_catalog']
        opening_matrix = _make_opening_matrix_ones(resources, projects)
        game['players'][pid]['cash_open'] = 1_000_000
        game['players'][pid]['resources_open'] = opening_matrix
        game['players'][pid].setdefault('quarters', {})[(game['year'], game['quarter'])] = {
            'cash_open': 1_000_000,
            'resources_open': opening_matrix,
        }
    return pid