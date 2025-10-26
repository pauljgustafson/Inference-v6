# app/__init__.py
from flask import Flask, redirect, url_for

# --- Import blueprints (NOTE: from .blueprints.*) ---
from .blueprints.game import bp as game_bp
from .blueprints.start import bp as start_bp
from .blueprints.kickoff import bp as kickoff_bp
from .blueprints.allocate import bp as allocate_bp
from .blueprints.develop import bp as develop_bp
from .blueprints.close import bp as close_bp
from .blueprints.api import bp as api_bp

# --- Services used by header helpers ---
from .services import state as state_svc, phases as phases_svc


def create_app():
    app = Flask(__name__)
    app.config.from_mapping(SECRET_KEY="dev")

    # --- Template globals for consistent header info ---
    app.add_template_global(lambda g: "Inference", name="header_title")
    app.add_template_global(lambda g: f"Q{g['quarter']} {g['year']}" if g else "", name="quarter_label")

    # Helper: current activity label
    def current_activity(game):
        """Return the human-friendly activity name based on the game's current phase."""
        return (game or {}).get("phase", "").capitalize()

    # Helper: names of players we are waiting on for this activity
    def waiting_on_list(game):
        """
        Return a list of company names the system is still waiting on.
        Modes:
          - simul_all: list players not in 'done'
          - solo_darling: the Market Darling
          - round_robin: the current player
        """
        if not game:
            return []

        phase = game.get("phase")
        y, q = game.get("year"), game.get("quarter")
        mode = phases_svc.PHASE_MODES.get(phase)
        players = game.get("players", {})

        ids = []
        if mode == "simultaneous":
            prog =  _ensure_progress_bucket(game) 
            done = set(prog.get("done", set()))
            ids = [pid for pid in game.get("join_sequence", []) if pid not in done]
        elif mode == "single_mode":
            if game.get("market_darling_id"):
                ids = [game["market_darling_id"]]
        elif mode == "sequential":
            current = state_svc.current_player(game)  # id of the player whose turn it is, or None
            if player:
                ids = [player]          # explicit override
            elif current:
                ids = [current]         # default to the current round-robin player
            else:
                ids = []                # nothing to show if no one is up

        names = [players.get(pid, {}).get("company_name") for pid in ids]
        return [n for n in names if n]

    # Helper: endpoint for the header Refresh button (handles lobby specially)
    def refresh_endpoint(game):
        """Return the correct endpoint for the header Refresh button."""
        if not game:
            return None
        return "start.lobby" if game.get("phase") == "lobby" else f"{game['phase']}.view"

    # Register helpers
    app.add_template_global(current_activity, name="current_activity")
    app.add_template_global(waiting_on_list, name="waiting_on_list")
    app.add_template_global(refresh_endpoint, name="refresh_endpoint")

    # --- Developer route: print a semicolon-delimited table of all routes ---
    @app.get("/__routes")
    def __routes():
        # Print registered Flask routes to the server console in semicolon-delimited format.
        rows = []
        for rule in app.url_map.iter_rules():
            func = app.view_functions.get(rule.endpoint)
            if not func:
                continue
            module = getattr(func, "__module__", "?")
            func_name = getattr(func, "__name__", "?")
            methods_sorted = sorted(list(rule.methods or []))  # include all methods as requested
            methods_str = ", ".join(methods_sorted)
            rows.append({
                "rule": str(rule),
                "methods": methods_str,
                "module": module,
                "function": func_name,
                "endpoint": rule.endpoint,
            })
        rows.sort(key=lambda r: (r["rule"], r["methods"]))
        print("================================================")
        print("URL Rule; Methods; Module; Function; Endpoint")
        for r in rows:
            print(f"{r['rule']};{r['methods']};{r['module']};{r['function']};{r['endpoint']}")
        print("================================================")
        # Return a small acknowledgment so the browser shows something
        return f"Printed {len(rows)} routes to console."

    # --- Register blueprints BEFORE defining index ---
    app.register_blueprint(start_bp)                   # /new, /join/<id>, /g/<id>/lobby
    app.register_blueprint(game_bp, url_prefix="/g")   # /g/<game_id>
    app.register_blueprint(kickoff_bp)
    app.register_blueprint(allocate_bp)
    app.register_blueprint(develop_bp)
    app.register_blueprint(close_bp)
    app.register_blueprint(api_bp)

    # Landing page → new game
    @app.get("/")
    def index():
        return redirect(url_for("start.new_view"))

    return app
