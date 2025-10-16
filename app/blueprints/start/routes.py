# app/blueprints/start/routes.py
from flask import render_template, request, redirect, url_for
from . import bp
from ...services import state


@bp.get("/new")
def new_game():
    """Display the new game form (host creates a new game)."""
    return render_template("new_game.html")


@bp.post("/new")
def create_game():
    """Create a new game and set the current player as host (p1)."""
    name = request.form.get("company_name", "Acme AI").strip() or "Acme AI"
    game = state.init_new_game(name)
    state.set_current_player(game["id"], "p1")
    return redirect(url_for("start.lobby", game_id=game["id"]))


@bp.get("/join/<game_id>")
def join(game_id):
    """Display the join page for an existing game."""
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for("start.new_game"))
    return render_template("join.html", game=game)


@bp.post("/join/<game_id>")
def do_join(game_id):
    """Handle join form submission and add player to the game."""
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for("start.new_game"))

    name = request.form.get("company_name", "NewCo AI").strip() or "NewCo AI"
    with state.game_lock(game):
        pid = state.join_game(game, name)

    state.set_current_player(game_id, pid)
    return redirect(url_for("start.lobby", game_id=game_id))


@bp.get("/g/<game_id>/lobby")
def lobby(game_id):
    """Display the lobby and determine if the current player is the host."""
    game = state.get_game(game_id)
    # host is the first seat; fallback to 'p1'
    host_pid = (game.get("join_sequence") or ["p1"])[0]
    current_pid = state.current_player_id(game_id)
    is_host = (current_pid == host_pid)
    return render_template("lobby.html", game=game, is_host=is_host)


@bp.post("/g/<game_id>/start")
def start_game(game_id):
    """Start the game if the current player is the host; otherwise bounce to lobby."""
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for("start.new_game"))

    host_pid = (game.get("join_sequence") or ["p1"])[0]
    current_pid = state.current_player_id(game_id)

    if current_pid != host_pid:
        # Only host can start; redirect to lobby without changing phase
        return redirect(url_for("start.lobby", game_id=game_id))

    with state.game_lock(game):
        game["phase"] = "kickoff"

    return redirect(url_for("kickoff.view", game_id=game_id))
