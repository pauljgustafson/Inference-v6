from __future__ import annotations
from typing import Dict, Any, List, Optional

def resources_catalog(game: Dict[str, Any]) -> List[Dict[str, Any]]:
    return game.get('resources_catalog') or []

def projects_catalog(game: Dict[str, Any]) -> List[Dict[str, Any]]:
    return game.get('projects_catalog') or []

def unit_cost(game: Dict[str, Any], resource_code: str) -> Optional[int]:
    for r in resources_catalog(game):
        if r['code'] == resource_code:
            return r['unit_cost']
    return None
