from __future__ import annotations
import threading
from contextlib import contextmanager
from typing import Dict, Any, Optional
from flask import session

games: Dict[str, Dict[str, Any]] = {}

def get_game(game_id: str) -> Optional[Dict[str, Any]]:
    return games.get(game_id)

@contextmanager
def game_lock(game: Dict[str, Any]):
    lock: threading.Lock = game.setdefault('_lock', threading.Lock())
    lock.acquire()
    try:
        yield
    finally:
        lock.release()

def set_current_player(game_id: str, player_id: str) -> None:
    mapping = session.setdefault('player_map', {})
    mapping[game_id] = player_id
    session['player_map'] = mapping

def current_player_id(game_id: str) -> Optional[str]:
    return (session.get('player_map') or {}).get(game_id)

def init_new_game(host_company_name: str) -> Dict[str, Any]:
    import uuid
    gid = str(uuid.uuid4())[:6]
    host_id = 'p1'
    game = {
        'id': gid,
        'year': 2025,
        'quarter': 1,
        'phase': 'lobby',
        'market_darling_id': host_id,
        'players': {host_id: {'id': host_id, 'company_name': host_company_name, 'join_order': 1}},
        'join_sequence': [host_id],
        'resources_catalog': [
            {'code': 'CASH', 'name': 'Cash', 'unit_cost': None},
            {'code': 'EMPLOYEE', 'name': 'AI Employees', 'unit_cost': 100000},
            {'code': 'GPU', 'name': 'GPUs', 'unit_cost': 15000},
        ],
        'projects_catalog': [
            {'code': 'PRODUCT', 'name': 'AI Products'},
            {'code': 'RESEARCH', 'name': 'AI Research'},
        ],
        'transaction_log': [],
        'activity_progress': {},
    }
    games[gid] = game
    ensure_openings_for_quarter(game)
    return game

def join_game(game: Dict[str, Any], company_name: str) -> str:
    existing = list(game['players'].keys())
    next_num = max([int(pid[1:]) for pid in existing] + [0]) + 1
    pid = f'p{next_num}'
    game['players'][pid] = {'id': pid, 'company_name': company_name, 'join_order': len(existing)+1}
    game['join_sequence'].append(pid)
    ensure_openings_for_quarter(game)
    return pid

def ensure_openings_for_quarter(game: Dict[str, Any]) -> None:
    for pid, p in game.get('players', {}).items():
        p.setdefault('cash_open', 1_000_000)
        p.setdefault('resources_open', {'PRODUCT': {'EMPLOYEE': 0, 'GPU': 0}, 'RESEARCH': {'EMPLOYEE': 0, 'GPU': 0}})
        p.setdefault('quarters', {}).setdefault((game['year'], game['quarter']),
            {'cash_open': p['cash_open'], 'resources_open': p['resources_open']})

def mark_done(game: Dict[str, Any], y: int, q: int, phase: str, pid: str) -> bool:
    key = (y, q, phase)
    prog = game.setdefault('activity_progress', {}).setdefault(key, {'done': set()})
    prog['done'].add(pid)
    return len(prog['done']) >= len(game.get('players', {}))

def set_round_robin_order(game: Dict[str, Any]) -> None:
    y, q = game['year'], game['quarter']
    key = (y, q, 'develop')
    order = rotate_from_darling(game)
    game.setdefault('activity_progress', {})[key] = {'turn_order': order, 'actor_index': 0}

def current_actor(game: Dict[str, Any]):
    y, q = game['year'], game['quarter']
    prog = game.get('activity_progress', {}).get((y, q, 'develop'), {})
    order = prog.get('turn_order', [])
    idx = prog.get('actor_index', 0)
    return order[idx] if order else None

def advance_actor(game: Dict[str, Any]) -> bool:
    y, q = game['year'], game['quarter']
    key = (y, q, 'develop')
    prog = game.get('activity_progress', {}).get(key, {})
    order = prog.get('turn_order', [])
    prog['actor_index'] = prog.get('actor_index', 0) + 1
    done = prog['actor_index'] >= len(order)
    game.setdefault('activity_progress', {})[key] = prog
    return done

def rotate_from_darling(game: Dict[str, Any]) -> list:
    order = game.get('join_sequence', [])
    darling = game.get('market_darling_id', order[0] if order else None)
    if not order or darling not in order:
        return order
    idx = order.index(darling)
    return order[idx:] + order[:idx]