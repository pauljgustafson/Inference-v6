from flask import render_template, redirect, url_for
from . import bp
from ...services import state, compute

@bp.get('/g/<game_id>/close')
def view(game_id):
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for('start.new_game'))
    pid = state.current_player_id(game_id) or 'p1'
    statement = compute.build_close_statement(game, pid)
    return render_template('close.html', game=game, statement=statement)

@bp.post('/g/<game_id>/close/ok')
def ok(game_id):
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for('start.new_game'))
    y, q = game['year'], game['quarter']
    pid = state.current_player_id(game_id) or 'p1'
    with state.game_lock(game):
        if state.mark_done(game, y, q, 'close', pid):
            compute.roll_to_next_quarter(game)
            game['phase'] = 'kickoff'
            return redirect(url_for('kickoff.view', game_id=game_id))
    return redirect(url_for('close.view', game_id=game_id))
