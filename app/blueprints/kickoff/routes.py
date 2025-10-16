# app/blueprints/kickoff/routes.py
from flask import render_template, redirect, url_for
from . import bp
from ...services import state, phases


@bp.get("/g/<game_id>/kickoff")
def view(game_id):
    """Kickoff screen. Only the Market Darling can click OK (solo_darling)."""
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for("start.new_game"))

    current_pid = state.current_player_id(game_id)
    darling_pid = game.get("market_darling_id")
    is_darling = (current_pid == darling_pid)

    # Useful for template display
    darling_name = game.get("players", {}).get(darling_pid, {}).get("company_name", "Market Darling")

    return render_template(
        "kickoff.html",
        game=game,
        is_darling=is_darling,
        darling_name=darling_name,
    )


@bp.post("/g/<game_id>/kickoff/ok")
def ok(game_id):
    """Advance to Allocate only if current session player is the Market Darling."""
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for("start.new_game"))

    current_pid = state.current_player_id(game_id)
    darling_pid = game.get("market_darling_id")

    # Guardrail: only the Darling can advance this solo_darling activity
    if current_pid != darling_pid:
        # Just bounce back; template messaging already tells them they’re waiting on the Darling.
        return redirect(url_for("kickoff.view", game_id=game_id))

    with state.game_lock(game):
        game["phase"] = phases.next_phase(game["phase"])  # kickoff -> allocate

    return redirect(url_for("allocate.view", game_id=game_id))
