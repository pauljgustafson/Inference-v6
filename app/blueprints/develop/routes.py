from flask import render_template, redirect, url_for
from . import bp
from ...services import state, flow


@bp.get("/g/<game_id>/develop")
def view(game_id):
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for("start.new_view"))

    # Standard GET guard
    if game.get('phase') != 'develop':
        return redirect(url_for(f"{game['phase']}.view", game_id=game_id))

    # Whose TURN is it? (retain seed for safety)
    player_id = state.current_player(game)
    if not player_id:
        state.set_round_robin_order(game)
        player_id = state.current_player(game)

    pid = state.current_player_id(game_id) or 'p1'
    vm = flow.serialize_view_model(game, pid)

    player = game["players"][player_id]
    company = player["company_name"]

    return render_template(
        "develop.html",
        game=game,
        game_id=game_id,
        player=player,
        player_id=player_id,
        company=company,
        year=game["year"],
        quarter=game["quarter"],
        **vm
    )


@bp.post("/g/<game_id>/develop/next")
def next_turn(game_id):
    """Advance to the next player's turn and redisplay Develop (progression delegated to flow)."""
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for("start.new_view"))
    pid = state.current_player_id(game_id) or 'p1'

    outcome = flow.handle_submit(game, pid, {})
    if outcome == flow.GO_NEXT:
        return redirect(url_for(f"{game['phase']}.view", game_id=game_id))
    return redirect(url_for("develop.view", game_id=game_id))


@bp.post('/g/<game_id>/develop/refresh')
def refresh(game_id):
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for('start.new_view'))
    pid = state.current_player_id(game_id) or 'p1'
    flow.handle_refresh(game, pid)
    return redirect(url_for('develop.view', game_id=game_id))
