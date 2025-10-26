from flask import jsonify, Response, request
from . import bp
from ...services import state
from datetime import datetime

@bp.get("/games/<game_id>/updates")
def updates(game_id):
    game = state.get_game(game_id)
    if not game:
        return jsonify({"error": "not found"}), 404
    since = int(request.args.get("since", 0))
    current = int(game.get("_version", 0))
    if current <= since:
        resp = Response(status=204)
        resp.headers["Cache-Control"] = "no-store"
        return resp
    payload = {
        "version": current,
        "phase": game.get("phase"),
        "updated_at": datetime.utcnow().isoformat() + "Z",
        "next_poll_ms": 6000,
    }
    return jsonify(payload), 200
