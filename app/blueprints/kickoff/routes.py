from flask import render_template, redirect, url_for
from . import bp
from ...services import state, flow


@bp.get("/g/<game_id>/kickoff")
def view(game_id):
    """Kickoff screen. Only the Market Darling can click OK (solo_darling)."""
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for("start.new_view"))

    # Standard GET guard: if phase moved, redirect to the current phase view
    if game.get('phase') != 'kickoff':
        return redirect(url_for(f"{game['phase']}.view", game_id=game_id))

    current_pid = state.current_player_id(game_id)
    vm = flow.serialize_view_model(game, current_pid)
    darling_pid = game.get("market_darling_id")
    is_darling = (current_pid == darling_pid)

    return render_template(
        "kickoff.html",
        game=game,
        game_id=game_id,
        current_pid=current_pid,
        darling_pid=darling_pid,
        is_darling=is_darling,
        **vm
    )


@bp.post("/g/<game_id>/kickoff/submit")
def submit(game_id):
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for("start.new_view"))

    current_pid = state.current_player_id(game_id)
    darling_pid = game.get("market_darling_id")

    # Guardrail preserved: only the Darling can advance this solo_darling activity
    if current_pid != darling_pid:
        return redirect(url_for("kickoff.view", game_id=game_id))

    # Delegate progression to flow (no manual phase mutation here)
    outcome = flow.handle_submit(game, current_pid, {})
    if outcome == flow.GO_NEXT:
        return redirect(url_for(f"{game['phase']}.view", game_id=game_id))

    return redirect(url_for("kickoff.view", game_id=game_id))
