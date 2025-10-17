from __future__ import annotations
from typing import Dict, Any, List
from datetime import datetime

def log(
    game: Dict[str, Any],
    player_id: str,
    description: str,
    *,
    resource: str,
    project: str,
    resource_delta: int,
    activity: str,
) -> None:
    y = game["year"]; q = game["quarter"]
    entry = {
        "Timestamp": datetime.now().isoformat(),
        "GameId": game["id"],
        "PlayerId": player_id,
        "Year": y,
        "Quarter": q,
        "Description": description,
        "Resource": resource,
        "Project": project,
        "ResourceDelta": int(resource_delta),
        "Activity": activity,
    }
    game.setdefault("transaction_log", []).append(entry)

def entries_for(
    game: Dict[str, Any],
    player_id: str,
    year: int,
    quarter: int,
) -> List[Dict[str, Any]]:
    return [
        t
        for t in game.get("transaction_log", [])
        if t["PlayerId"] == player_id and t["Year"] == year and t["Quarter"] == quarter
    ]

def sum_resource_delta(
    game: Dict[str, Any],
    player_id: str,
    year: int,
    quarter: int,
    resource: str,
    project: str = "",
) -> int:
    return sum(
        t["ResourceDelta"]
        for t in entries_for(game, player_id, year, quarter)
        if t["Resource"] == resource and t["Project"] == project
    )
