from __future__ import annotations
from typing import List, Dict, Any

DEFAULT_RESOURCES: List[Dict[str, Any]] = [
    {"code": "CASH",     "name": "Cash",               "unit_cost": None},
    {"code": "EMPLOYEE", "name": "AI Employees",       "unit_cost": 100000},
    {"code": "GPU",      "name": "GPUs",               "unit_cost": 15000},
    {"code": "DATASET",  "name": "Training Datasets",  "unit_cost": 10000},
]

DEFAULT_PROJECTS: List[Dict[str, Any]] = [
    {"code": "EDU",        "name": "AI Product for Education"},
    {"code": "DEF",        "name": "AI Product for Defense"},
    {"code": "FIN",        "name": "AI Product for Finance"},
    {"code": "HLTH",       "name": "AI Product for Healthcare"},
    {"code": "RESEARCH",   "name": "AI Research"},
    {"code": "MLOPS",      "name": "MLOps"},
    {"code": "UNASSIGNED", "name": "Unassigned"},
]

def resources_catalog(game: Dict[str, Any]) -> List[Dict[str, Any]]:
    return game.get("resources_catalog") or DEFAULT_RESOURCES

def projects_catalog(game: Dict[str, Any]) -> List[Dict[str, Any]]:
    return game.get("projects_catalog") or DEFAULT_PROJECTS

def project_by_code(game: Dict[str, Any], code: str) -> Dict[str, Any]:
    for p in projects_catalog(game):
        if p["code"] == code:
            return p
    raise KeyError(f"Unknown project code: {code}")

def resource_by_code(game: Dict[str, Any], code: str) -> Dict[str, Any]:
    for r in resources_catalog(game):
        if r["code"] == code:
            return r
    raise KeyError(f"Unknown resource code: {code}")
