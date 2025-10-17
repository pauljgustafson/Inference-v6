from __future__ import annotations
from typing import Dict, Any
from .ledger import entries_for, sum_resource_delta
from .catalogs import projects_catalog, resources_catalog
from .phases import next_year_quarter, rotate_market_darling_left

def build_close_statement(game: Dict[str, Any], player_id: str) -> Dict[str, Any]:
    y = game['year']; q = game['quarter']
    player = game['players'][player_id]
    txs = entries_for(game, player_id, y, q)
    cash_open = player.get('cash_open', 0)
    cash_delta = sum_resource_delta(game, player_id, y, q, resource='CASH', project='')
    cash_close = cash_open + cash_delta
    res_open = player.get('resources_open', {})
    res_close = {}
    for proj in [p['code'] for p in projects_catalog(game)]:
        res_close[proj] = {}
        for rsrc in [r['code'] for r in resources_catalog(game) if r['code'] != 'CASH']:
            open_qty = res_open.get(proj, {}).get(rsrc, 0)
            delta = sum_resource_delta(game, player_id, y, q, resource=rsrc, project=proj)
            res_close[proj][rsrc] = open_qty + delta
    return {'cash_open': cash_open, 'cash_close': cash_close, 'resources_open': res_open,
        'resources_close': res_close, 'transactions': txs}

def roll_to_next_quarter(game: Dict[str, Any]) -> None:
    y = game['year']; q = game['quarter']
    staged = {}
    for pid, p in game.get('players', {}).items():
        stmt = build_close_statement(game, pid)
        staged[pid] = {'cash_open': stmt['cash_close'], 'resources_open': stmt['resources_close']}
    ny, nq = next_year_quarter(y, q)
    game['year'], game['quarter'] = ny, nq
    for pid, p in game.get('players', {}).items():
        p['cash_open'] = staged[pid]['cash_open']
        p['resources_open'] = staged[pid]['resources_open']
        p.setdefault('quarters', {})[(ny, nq)] = {'cash_open': p['cash_open'], 'resources_open': p['resources_open']}
    rotate_market_darling_left(game)