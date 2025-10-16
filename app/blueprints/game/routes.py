from flask import redirect, url_for
from . import bp
from ...services import state

@bp.get('/<game_id>')
def dashboard(game_id):
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for('start.new_game'))
    phase = game['phase']
    if phase == 'lobby':
        return redirect(url_for('start.lobby', game_id=game_id))
    return redirect(url_for(f'{phase}.view', game_id=game_id))
