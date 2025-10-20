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
    pm = (session.get('player_map') or {})
    pm[game_id] = player_id
    session['player_map'] = pm

def current_player_id(game_id: str) -> Optional[str]:
    return (session.get('player_map') or {}).get(game_id)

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

def _make_opening_matrix_ones(resources, projects):
    codes = [r['code'] for r in resources if r['code'] != 'CASH']
    mat = {}
    for p in projects:
        prow = {}
        for rc in codes:
            prow[rc] = 1
        mat[p['code']] = prow
    return mat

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

def mark_done(game: Dict[str, Any], y: int, q: int, phase: str, pid: str) -> bool:
    key = (y, q, phase)
    prog = game.setdefault('activity_progress', {}).setdefault(key, {'done': set()})
    prog['done'].add(pid)
    return len(prog['done']) >= len(game.get('players', {}))

def set_round_robin_order(game: Dict[str, Any]) -> None:
    y = game['year']; q = game['quarter']
    order = game.get('join_sequence', [])
    darling = game.get('market_darling_id', order[0] if order else None)
    if darling in order:
        idx = order.index(darling)
        order = order[idx:] + order[:idx]
    key = (y, q, 'develop')
    game.setdefault('activity_progress', {})[key] = {'turn_order': order, '_index': 0}
