from flask import render_template, request, redirect, url_for
from werkzeug.routing import BuildError
from . import bp
from ...services import state, catalogs, ledger, flow


def _is_locked(game, pid):
    y, q = game['year'], game['quarter']
    prog = game.get('activity_progress', {}).get((y, q, 'allocate'), {})
    done = prog.get('done') or set()
    return pid in done


def _opening_matrix(game, pid):
    player = game['players'][pid]
    ropen = player.get('resources_open', {})
    res_codes = [r['code'] for r in catalogs.resources_catalog(game) if r['code'] != 'CASH']
    proj_codes = [p['code'] for p in catalogs.projects_catalog(game)]
    matrix = {r: {} for r in res_codes}
    for prj in proj_codes:
        row = ropen.get(prj, {})
        for r in res_codes:
            matrix[r][prj] = int(row.get(r, 0))
    return matrix


def _redirect_to_develop(game_id):
    for ep in ('develop.view', 'develop.index', 'develop.home', 'develop.develop'):
        try:
            return redirect(url_for(ep, game_id=game_id))
        except BuildError:
            continue
    try:
        return redirect(f"/g/{game_id}/develop")
    except Exception:
        return redirect(url_for('allocate.view', game_id=game_id))


@bp.get("/g/<game_id>/allocate")
def view(game_id):
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for('start.new_view'))
    # Standard GET guard so stale tabs go to the current phase
    if game.get('phase') != 'allocate':
        return redirect(url_for(f"{game['phase']}.view", game_id=game_id))

    pid = state.current_player_id(game_id) or 'p1'
    viewer_id = pid
    vm = flow.serialize_view_model(game, viewer_id)

    company = game['players'][pid]['company_name']
    locked = _is_locked(game, pid)
    opening = _opening_matrix(game, pid)
    totals = {r: sum(opening[r].values()) for r in opening.keys()}

    projects = catalogs.projects_catalog(game)
    resources = [r for r in catalogs.resources_catalog(game) if r['code'] != 'CASH']

    return render_template(
        'allocate.html',
        game=game, game_id=game_id,
        company=company,
        year=game['year'], quarter=game['quarter'],
        opening=opening, totals=totals, current=opening, locked=locked,
        resources=resources, projects=projects,
        **vm
    )


@bp.post('/g/<game_id>/allocate/submit')
def submit(game_id):
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for('start.new_view'))
    pid = state.current_player_id(game_id) or 'p1'
    y, q = game['year'], game['quarter']

    if _is_locked(game, pid):
        # Already done; keep UX consistent while routing through flow for centralized handling
        outcome = flow.handle_submit(game, pid, {'reason': 'already_locked'})
        if outcome == flow.GO_NEXT:
            return _redirect_to_develop(game_id)
        return redirect(url_for('allocate.view', game_id=game_id))

    opening = _opening_matrix(game, pid)
    res_codes = [r['code'] for r in catalogs.resources_catalog(game) if r['code'] != 'CASH']

    # Original project map + editable set
    proj_map = {'edu': 'EDU', 'def': 'DEF', 'fin': 'FIN', 'hlth': 'HLTH', 'res': 'RESEARCH'}
    editable_codes = set(proj_map.values())

    updated = {r: opening[r].copy() for r in res_codes}
    totals = {r: sum(opening[r].values()) for r in res_codes}

    errors = []
    for r in res_codes:
        mlops = opening[r].get('MLOPS', 0)
        edits = {}
        for key, proj_code in proj_map.items():
            field = f"{r}|{key}"
            raw = (request.form.get(field, "")).strip()
            if raw == "":
                errors.append(f"Missing value for {r} → {proj_code}")
                continue
            try:
                val = int(raw)
            except ValueError:
                errors.append(f"Invalid integer for {r} → {proj_code}")
                continue
            if val < 0:
                errors.append(f"{r} → {proj_code} must be ≥ 0")
            edits[proj_code] = val
        if errors:
            continue
        editable_sum = sum(edits.values())
        total = totals[r]
        unassigned = total - (mlops + editable_sum)
        for pc, v in edits.items():
            updated[r][pc] = v
        updated[r]['MLOPS'] = mlops
        updated[r]['UNASSIGNED'] = unassigned

    if errors:
        projects = catalogs.projects_catalog(game)
        resources = [r for r in catalogs.resources_catalog(game) if r['code'] != 'CASH']
        return render_template(
            'allocate.html',
            game=game, game_id=game_id,
            company=game['players'][pid]['company_name'],
            year=y, quarter=q,
            opening=opening, totals=totals, current=updated, locked=False,
            resources=resources, projects=projects,
            **flow.serialize_view_model(game, pid)
        )

    # Invariants (unchanged)
    for r in res_codes:
        if sum(updated[r].values()) != totals[r]:
            return redirect(url_for('allocate.view', game_id=game_id))
        for pc in editable_codes:
            if updated[r][pc] < 0:
                return redirect(url_for('allocate.view', game_id=game_id))

    # Write ledger entries (business logic preserved)
    with state.game_lock(game):
        for r in res_codes:
            for pc in editable_codes:
                delta = int(updated[r][pc] - opening[r][pc])
                if delta != 0:
                    ledger.log(
                        game, pid,
                        description=f"Allocate {delta:+d} {r} to {pc}",
                        resource=r, project=pc, resource_delta=delta, activity='allocate'
                    )

    # Delegate ONLY progression to flow
    outcome = flow.handle_submit(game, pid, {"alloc": updated, "totals": totals})
    if outcome == flow.GO_NEXT:
        if game.get('phase') == 'develop':
            state.set_round_robin_order(game)
        return _redirect_to_develop(game_id)

    return redirect(url_for('allocate.view', game_id=game_id))


@bp.post('/g/<game_id>/allocate/refresh')
def refresh(game_id):
    game = state.get_game(game_id)
    if not game:
        return redirect(url_for('start.new_view'))
    pid = state.current_player_id(game_id) or 'p1'
    flow.handle_refresh(game, pid)
    return redirect(url_for('allocate.view', game_id=game_id))
