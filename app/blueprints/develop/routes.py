from flask import render_template, redirect, url_for
from . import bp
from ...services import state, phases, deck

@bp.get('/g/<game_id>/develop')
def view(game_id):
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for('start.new_game'))
    with state.game_lock(game):
        if (game['year'], game['quarter'], 'develop') not in game.get('activity_progress', {}):
            state.set_round_robin_order(game)
        actor = state.current_actor(game)
        card = deck.draw(game, actor) if actor else None
        effects = deck.parse_effects(card) if card else []
    return render_template('develop.html', game=game, card=card, effects=effects, actor=actor)

@bp.post('/g/<game_id>/develop/resolve')
def resolve(game_id):
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for('start.new_game'))
    with state.game_lock(game):
        if state.advance_actor(game):
            game['phase'] = phases.next_phase(game['phase'])
            return redirect(url_for('close.view', game_id=game_id))
    return redirect(url_for('develop.view', game_id=game_id))
