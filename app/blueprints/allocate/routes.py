from flask import render_template, request, redirect, url_for
from . import bp
from ...services import state, catalogs, ledger, phases

@bp.get('/g/<game_id>/allocate')
def view(game_id):
    game = state.get_game(game_id)
    resources = [r for r in catalogs.resources_catalog(game) if r['code'] != 'CASH']
    projects = catalogs.projects_catalog(game)
    return render_template('allocate.html', game=game, resources=resources, projects=projects)

@bp.post('/g/<game_id>/allocate/submit')
def submit(game_id):
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for('start.new_view'))
    pid = state.current_player_id(game_id) or 'p1'

    # Parse quantities from form: qty[<project>][<resource>] = n
    qty = {}
    for k, v in request.form.items():
        if not k.startswith('qty['):
            continue
        try:
            inside = k[len('qty['):-1]  # "<proj>][<rsrc>"
            proj, rsrc = inside.split('][')
            n = int(v or 0)
        except Exception:
            continue
        qty.setdefault(proj, {})[rsrc] = n

    from ...services.catalogs import unit_cost
    # Write ledger entries and update state atomically
    y, q = game['year'], game['quarter']
    with state.game_lock(game):
        # Record allocations: +resource to project, and cash cost (if any unit_cost exists)
        for proj, row in qty.items():
            for rsrc, n in row.items():
                if n <= 0:
                    continue
                # +resource to the project
                ledger.log(game, pid, description=f'Allocate {n} {rsrc} to {proj}',
                           resource=rsrc, project=proj, resource_delta=int(n), activity='allocate')
                # Cash spend if unit cost is defined
                c = unit_cost(game, rsrc)
                if c is not None and c > 0:
                    ledger.log(game, pid, description=f'Buy {n} {rsrc} for {proj}',
                               resource='CASH', project='', resource_delta=int(-c * n), activity='allocate')

        # Mark player done for this phase; if last, advance to next phase
        if state.mark_done(game, y, q, 'allocate', pid):
            state.set_round_robin_order(game)
            game['phase'] = phases.next_phase(game['phase'])
            return redirect(url_for('develop.view', game_id=game_id))

    # Otherwise return to the allocate view (others may still be working)
    return redirect(url_for('allocate.view', game_id=game_id))


@bp.post('/g/<game_id>/allocate/ok')
def ok(game_id):
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for('start.new_view'))
    pid = state.current_player_id(game_id) or 'p1'
    y, q = game['year'], game['quarter']
    with state.game_lock(game):
        if state.mark_done(game, y, q, 'allocate', pid):
            state.set_round_robin_order(game)
            game['phase'] = phases.next_phase(game['phase'])
            return redirect(url_for('develop.view', game_id=game_id))
    return redirect(url_for('allocate.view', game_id=game_id))