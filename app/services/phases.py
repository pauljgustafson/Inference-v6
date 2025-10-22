from __future__ import annotations
from typing import Dict, Any, List, Tuple

PHASES_ORDER = ['kickoff','allocate','develop','close']
PHASE_MODES = { 'kickoff':'solo_darling', 'allocate':'simul_all', 'develop':'round_robin', 'close':'simul_all' }

def next_phase(phase: str) -> str:
    i = PHASES_ORDER.index(phase)
    return PHASES_ORDER[(i+1) % len(PHASES_ORDER)]

def next_year_quarter(y: int, q: int) -> Tuple[int,int]:
    return (y, q+1) if q < 4 else (y+1, 1)

def rotate_market_darling_left(game: Dict[str, Any]) -> None:
    order: List[str] = game.get('join_sequence', [])
    if not order: return
    current = game.get('market_darling_id', order[0])
    if current not in order:
        game['market_darling_id'] = order[0]; return
    idx = (order.index(current) + 1) % len(order)
    game['market_darling_id'] = order[idx]


# --- Unified Activity Definitions (added by Phase 0) ---
# Keep legacy PHASES_ORDER / PHASE_MODES for compatibility.
PHASES_ORDER = PHASES_ORDER  # already declared above
PHASE_DEFINITIONS: dict[str, dict] = {
    "kickoff":  {"code": "kickoff",  "blueprint": "kickoff",  "mode": "single_mode"},
    "allocate": {"code": "allocate", "blueprint": "allocate", "mode": "simultaneous"},
    "develop":  {"code": "develop",  "blueprint": "develop",  "mode": "sequential"},
    "close":    {"code": "close",    "blueprint": "close",    "mode": "simultaneous"},
}
# next_phase already defined above
