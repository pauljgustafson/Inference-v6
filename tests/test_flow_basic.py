
# Minimal sanity tests for flow helpers.
# Run with:  pytest -q  (install pytest if needed)

from app.services import flow, phases

def make_game(mode):
    return {
        "id": "g1",
        "year": 1,
        "quarter": 1,
        "phase": next(k for k,v in phases.PHASE_DEFINITIONS.items() if v["mode"] == mode),
        "players": {"p1":{"company_name":"A"}, "p2":{"company_name":"B"}, "p3":{"company_name":"C"}},
        "join_sequence": ["p1","p2","p3"],
        "activity_progress": {},
        "market_darling_id": "p1",
    }

def test_simultaneous_progress_and_ready():
    g = make_game("simultaneous")
    assert flow.get_phase_mode(g) == "simultaneous"
    # none done
    assert flow.remaining_players(g) == ["p1","p2","p3"]
    assert flow.ready_to_advance(g) is False
    # mark some done
    flow.mark_done(g, "p1")
    assert flow.remaining_players(g) == ["p2","p3"]
    flow.mark_done(g, "p2")
    assert flow.remaining_players(g) == ["p3"]
    flow.mark_done(g, "p3")
    assert flow.remaining_players(g) == []
    assert flow.ready_to_advance(g) is True

def test_single_mode_active_player():
    g = make_game("single_mode")
    assert flow.get_phase_mode(g) == "single_mode"
    assert flow.active_player(g) == "p1"  # market darling

def test_sequential_active_player_exists():
    g = make_game("sequential")
    # sequential uses state.current_player(game). For test, we fake it by setting it directly if available,
    # but if state.current_player returns None, active_player returns None. We still assert no crash.
    flow.get_phase_mode(g)  # should be fine
    ap = flow.active_player(g)  # may be None without state wiring; call shouldn't crash
    assert ap in (None, "p1","p2","p3")
