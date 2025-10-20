from flask import render_template, redirect, url_for
from . import bp
from ...services import state

@bp.get("/g/<game_id>/develop")
def view(game_id):
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for("start.new_view"))

    # Whose TURN is it?
    player_id = state.current_player(game)
    if not player_id:
        # If missing on first entry, seed turn order for this quarter then retry.
        state.set_round_robin_order(game)
        player_id = state.current_player(game)

    # Use clearly named locals to avoid any 'player' vs 'players' typos.
    player_row = game["players"][player_id]
    company = player_row["company_name"]

    return render_template(
        "develop.html",
        game=game,
        game_id=game_id,
        player_id=player_id,
        player=player_row,         # <- explicit local, always defined
        company=company,
        year=game["year"],
        quarter=game["quarter"],
    )


@bp.post("/g/<game_id>/develop/next")
def next_turn(game_id):
    """Advance to the next player's turn (cyclic) and redisplay Develop."""
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for("start.new_view"))

    state.advance_player(game)
    return redirect(url_for("develop.view", game_id=game_id))