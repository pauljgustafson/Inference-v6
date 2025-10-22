from flask import render_template, redirect, url_for
from . import bp
from ...services import state, compute, flow


@bp.get('/g/<game_id>/close')
def view(game_id):
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for('start.new_view'))

    # Standard GET guard
    if game.get('phase') != 'close':
        return redirect(url_for(f"{game['phase']}.view", game_id=game_id))

    pid = state.current_player_id(game_id) or 'p1'
    vm = flow.serialize_view_model(game, pid)

    statement = compute.build_close_statement(game, pid)
    return render_template('close.html', game=game, statement=statement, **vm)


@bp.post('/g/<game_id>/close/submit')
def submit(game_id):
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for('start.new_view'))
    pid = state.current_player_id(game_id) or 'p1'

    outcome = flow.handle_submit(game, pid, {})
    if outcome == flow.GO_NEXT:
        # Per spec: roll the quarter AFTER GO_NEXT (then the new phase will be kickoff)
        compute.roll_to_next_quarter(game)
        return redirect(url_for(f"{game['phase']}.view", game_id=game_id))

    return redirect(url_for('close.view', game_id=game_id))


@bp.post('/g/<game_id>/close/refresh')
def refresh(game_id):
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for('start.new_view'))
    pid = state.current_player_id(game_id) or 'p1'
    flow.handle_refresh(game, pid)
    return redirect(url_for('close.view', game_id=game_id))
