from __future__ import annotations
from typing import Dict, Any, List, Optional
import csv, random, pathlib

DECK_PATH = pathlib.Path(__file__).resolve().parents[2] / 'decks' / 'develop.csv'

def ensure_deck(game: Dict[str, Any]) -> None:
    if '_deck' not in game or not game['_deck']:
        rows: List[Dict[str, Any]] = []
        if DECK_PATH.exists():
            with open(DECK_PATH, newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
        random.shuffle(rows)
        game['_deck'] = rows

def draw(game: Dict[str, Any], player_id: str) -> Optional[Dict[str, Any]]:
    ensure_deck(game)
    if not game['_deck']:
        return None
    return game['_deck'].pop()

def parse_effects(card: Dict[str, Any]) -> List[Dict[str, Any]]:
    effects: List[Dict[str, Any]] = []
    if not card: return effects
    n = 1
    while True:
        d = card.get(f'Effect{n}_Description')
        r = card.get(f'Effect{n}_Resource')
        p = card.get(f'Effect{n}_Project', '')
        delta = card.get(f'Effect{n}_ResourceDelta')
        if not d and not r and not delta:
            break
        if r and delta:
            try: rd = int(delta)
            except Exception: rd = 0
            effects.append({'description': d or '', 'resource': r, 'project': p or '', 'resource_delta': rd})
        n += 1
    return effects
